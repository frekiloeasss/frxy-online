# -*- coding: utf-8 -*-
"""ICE/DTLS/SCTP state transport; the existing reliable battle channel is retained."""
import json
import threading
import time
import zlib
from local_rtc_worker import Worker, native_path

try:
    import urllib2 as http
    from urllib import quote
except ImportError:
    import urllib.request as http
    from urllib.parse import quote

ACTIVE = {}


class Peer(object):
    def __init__(self, config):
        raise RuntimeError('P2P_DISABLED')
        self.config = config
        self.uid = config['user_id']
        self.host = self.uid == config['host']
        self.remote = next(p['user_id'] for p in config['lineup'] if p.get('user_id') and p['user_id'] != self.uid)
        self.running = True
        self.worker = None
        self.lock = threading.RLock()
        self.pending = []
        self.sequence = 0
        self.ack = 0
        self.last_ack = self.last_frame = self.last_contact = 0
        self.snapshot = None
        self.sent_at = {}
        self.metrics = dict(route='relay', ice_route='pending', rtc_sent=0, rtc_received=0,
                            direct_frames=0, relay_frames=0, p2p_rtt_ms=0, receive_error=None)
        ACTIVE[config['match_id']] = self
        thread = threading.Thread(target=self.signal_loop)
        thread.daemon = True
        thread.start()

    def close(self):
        self.running = False
        if self.worker:
            self.worker.close()

    def healthy(self):
        return self.running and time.time() - (self.last_ack if self.host else self.last_frame) < .35

    def send(self, value):
        if not self.worker:
            return
        value.update(match_id=self.config['match_id'], user_id=self.uid)
        raw = json.dumps(value, separators=(',', ':')).encode('utf8')
        if len(raw) > 524288:
            return
        packet = zlib.compress(raw, 1)
        code, _ = self.worker.rpc(b'S' + packet)
        if code >= 0:
            self.metrics['rtc_sent'] += len(packet)

    def publish(self, frame):
        if time.time() - self.last_contact > 2:
            return
        self.sent_at[frame['tick']] = time.time()
        self.sent_at = {k: v for k, v in self.sent_at.items() if time.time() - v < 2}
        try:
            self.send(dict(kind='snapshot', frame=frame))
        except Exception:
            self.last_ack = 0

    def signal_loop(self):
        while self.running:
            try:
                with self.lock:
                    body = dict(match_id=self.config['match_id'], messages=list(self.pending[:32]), ack=self.ack)
                request = http.Request(self.config['url'] + '/api/battle/rtc', json.dumps(body).encode('utf8'),
                                       {'Content-Type': 'application/json', 'Cookie': 'local_session=' + self.config['session']})
                response = http.urlopen(request, timeout=2)
                try:
                    result = json.loads(response.read(262144))
                finally:
                    response.close()
                if not self.running:
                    return
                if self.worker is None:
                    # STUN discovers an endpoint; it never carries battle data.
                    stun = result.get('stun', 'stun:stun.l.google.com:19302')
                    if not isinstance(stun, (str, type(u''))) or not stun.startswith('stun:') or '\n' in stun:
                        raise ValueError('invalid STUN endpoint')
                    worker = Worker([native_path()])
                    try:
                        code, _ = worker.rpc(b'C0' + stun.encode('ascii') + b'\n')
                        if code < 0:
                            raise IOError('RTC create failed')
                        self.worker = worker
                        if not self.running:
                            worker.close()
                            return
                        if self.host and worker.rpc(b'O')[0] < 0:
                            raise IOError('RTC offer failed')
                    except Exception:
                        worker.close()
                        self.worker = None
                        raise
                    thread = threading.Thread(target=self.receive_loop)
                    thread.daemon = True
                    thread.start()
                with self.lock:
                    self.pending[:] = [m for m in self.pending if m['seq'] > result['accepted']]
                for message in result['messages']:
                    if message['seq'] <= self.ack:
                        continue
                    if message['seq'] != self.ack + 1:
                        raise IOError('RTC signal sequence gap')
                    kind = {'offer': b'o', 'answer': b'a', 'candidate': b'c'}[message['kind']]
                    if self.worker.rpc(kind + message['value'].encode('utf8'))[0] < 0:
                        raise IOError('RTC remote signal rejected')
                    self.ack = message['seq']
            except Exception as error:
                self.metrics['signal_error'] = type(error).__name__
            for _ in range(5):
                if not self.running:
                    return
                time.sleep(.05)

    def receive_loop(self):
        probe_at = 0
        while self.running:
            try:
                code, event = self.worker.rpc(b'P')
                if code > 0:
                    kind, payload = event[:1], event[1:]
                    if kind in (b'o', b'a', b'c'):
                        with self.lock:
                            if len(self.pending) >= 128:
                                raise IOError('RTC signaling overflow')
                            self.sequence += 1
                            self.pending.append(dict(seq=self.sequence, kind={b'o': 'offer', b'a': 'answer', b'c': 'candidate'}[kind], value=payload.decode('utf8')))
                    elif kind == b'm':
                        self.receive(payload)
                if time.time() - probe_at > .5:
                    route = self.worker.rpc(b'T')[0]
                    self.metrics['ice_route'] = {0: 'pending', 1: 'direct', 2: 'turn'}.get(route, 'failed')
                    self.send(dict(kind='probe'))
                    probe_at = time.time()
                if code <= 0:
                    time.sleep(.01)
            except Exception as error:
                self.metrics['receive_error'] = type(error).__name__
                self.last_ack = self.last_frame = 0
                time.sleep(.1)

    def receive(self, packet):
        decoder = zlib.decompressobj()
        raw = decoder.decompress(packet, 524289)
        if len(raw) > 524288 or decoder.unconsumed_tail or decoder.unused_data:
            return
        value = json.loads(raw)
        if value.get('match_id') != self.config['match_id'] or value.get('user_id') != self.remote:
            return
        self.metrics['rtc_received'] += len(packet)
        self.last_contact = time.time()
        kind = value.get('kind')
        if kind == 'probe':
            self.send(dict(kind='probe_ack'))
        elif kind == 'snapshot' and not self.host:
            frame = value.get('frame')
            if not isinstance(frame, dict) or not isinstance(frame.get('tick'), (int, float)) or not isinstance(frame.get('entities'), list):
                return
            if not self.snapshot or frame['tick'] > self.snapshot['tick']:
                self.snapshot = frame
                self.last_frame = time.time()
                self.metrics['direct_frames'] += 1
            self.send(dict(kind='snapshot_ack', tick=frame['tick']))
        elif kind == 'snapshot_ack' and self.host:
            sent = self.sent_at.get(value.get('tick'))
            if sent and time.time() - sent < .35:
                self.last_ack = time.time()
                self.metrics['p2p_rtt_ms'] = (time.time() - sent) * 1000
                self.metrics['direct_frames'] += 1


def enable():
    return  # P2P_DISABLED: retained implementation is inactive
    import local_peer_transport as base
    base.Peer = Peer
    base.ACTIVE = ACTIVE
    base.enable()
    import local_battle_sync as battle
    old_label = battle.HeroSync.update_network_label
    def label(sync):
        old_label(sync)
        peer = ACTIVE.get(sync.config['match_id'])
        node = getattr(sync, 'network_label', None)
        if peer and node and sync.connected:
            route = peer.metrics.get('ice_route') if peer.healthy() else 'fallback'
            text = {'direct': u'P2P状态直连', 'turn': u'TURN状态中转'}.get(route, u'服务器中转')
            node.setString((text + u' | 可靠通道 %.0fms' % sync.network.get('rtt_ms', 0)).encode('utf8'))
    battle.HeroSync.update_network_label = label
