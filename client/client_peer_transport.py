# coding: utf-8
"""Authenticated UDP state fast path; reliable gameplay events retain HTTP relay.

No engine objects are accessed by either network thread. No account cookie is
sent to peers or STUN. Loss of snapshot acknowledgements restores relay frames.
"""
import hashlib
import hmac
import json
import os
import socket
import struct
import threading
import time
import zlib

ACTIVE = {}
MAGIC = b'FRP1'
HEADER = struct.Struct('!4sIQHH')
CHUNK = 1000
LIMIT = 524288


def equal(a, b):
    if len(a) != len(b):
        return False
    return not any(x ^ y for x, y in zip(bytearray(a), bytearray(b)))


class Frames(object):
    def __init__(self, key, remote):
        self.key, self.remote = key, remote
        self.groups = {}
        self.latest = 0

    def packets(self, uid, seq, value):
        raw = json.dumps(value, separators=(',', ':')).encode('utf8')
        if len(raw) > LIMIT:
            raise ValueError('peer frame too large')
        data = zlib.compress(raw, 1)
        count = (len(data) + CHUNK - 1) // CHUNK
        for index in range(count):
            packet = HEADER.pack(MAGIC, uid, seq, index, count) + data[index*CHUNK:(index+1)*CHUNK]
            yield packet + hmac.new(self.key, packet, hashlib.sha256).digest()

    def receive(self, packet):
        if not HEADER.size + 32 < len(packet) <= HEADER.size + CHUNK + 32:
            return None
        body, signature = packet[:-32], packet[-32:]
        if not equal(signature, hmac.new(self.key, body, hashlib.sha256).digest()):
            return None
        magic, uid, seq, index, count = HEADER.unpack(body[:HEADER.size])
        if magic != MAGIC or uid != self.remote or not 0 <= index < count <= 525 or seq <= self.latest:
            return None
        now = time.time()
        self.groups = {k: v for k, v in self.groups.items() if now-v[0] < .5}
        if seq not in self.groups:
            if len(self.groups) >= 4:
                del self.groups[min(self.groups)]
            self.groups[seq] = (now, count, {})
        group = self.groups[seq]
        if group[1] != count:
            return None
        group[2][index] = body[HEADER.size:]
        if len(group[2]) != count:
            return None
        compressed = b''.join(group[2][i] for i in range(count))
        del self.groups[seq]
        decoder = zlib.decompressobj()
        raw = decoder.decompress(compressed, LIMIT + 1)
        if (len(raw) > LIMIT or decoder.unconsumed_tail or len(compressed) < 6 or
                (zlib.adler32(raw) & 0xffffffff) != struct.unpack('!I', compressed[-4:])[0]):
            return None
        value = json.loads(raw)
        if not isinstance(value, dict):
            return None
        self.latest = seq
        return value


class Peer(object):
    def __init__(self, config):
        raise RuntimeError('P2P_DISABLED')
        self.config = config
        self.uid = config['user_id']
        self.host = self.uid == config['host']
        self.remote = next(p['user_id'] for p in config['lineup'] if p.get('user_id') and p['user_id'] != self.uid)
        self.sock = self.open_socket(config)
        self.sock.settimeout(.1)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1048576)
        self.lock = threading.RLock()
        self.frames = None
        self.seq = int(time.time()*1000000)
        self.candidates, self.targets = [], []
        self.address = None
        self.running = True
        self.last_ack, self.last_frame = 0, 0
        self.last_contact = 0
        self.snapshot = None
        self.sent_at = {}
        self.stun_transactions = {}
        self.metrics = dict(route='relay', udp_sent=0, udp_received=0, direct_frames=0,
                            relay_frames=0, p2p_rtt_ms=0, candidates=0, peer_candidates=0,
                            udp_packets=0, receive_error=None)
        ACTIVE[config['match_id']] = self
        for target in (self.receive_loop, self.discover):
            thread = threading.Thread(target=target)
            thread.daemon = True
            thread.start()

    def open_socket(self, config):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind(('', 0))
            return sock
        except Exception:
            sock.close()
            raise

    def accepts(self, address):
        return True

    def close(self):
        self.running = False
        self.sock.close()

    def healthy(self):
        return self.running and time.time() - (self.last_ack if self.host else self.last_frame) < .35

    def send(self, value, targets=None):
        with self.lock:
            if not self.frames:
                return
            self.seq += 1
            destinations = targets or ([self.address] if self.healthy() and self.address else self.targets)
            for packet in self.frames.packets(self.uid, self.seq, value):
                for address in destinations:
                    try:
                        self.sock.sendto(packet, tuple(address))
                        self.metrics['udp_sent'] += len(packet)
                    except socket.error:
                        pass

    def publish(self, frame):
        # Failed traversal only sends tiny probes, never duplicates all snapshots.
        if time.time() - self.last_contact > 2:
            return
        tick = frame['tick']
        self.sent_at[tick] = time.time()
        self.sent_at = {k: v for k, v in self.sent_at.items() if time.time()-v < 2}
        try:
            self.send(dict(kind='snapshot', frame=frame))
        except (ValueError, TypeError):
            self.last_ack = 0

    def receive_loop(self):
        while self.running:
            try:
                packet, address = self.sock.recvfrom(1200)
                if not self.accepts(address):
                    continue
                if packet[:4] != MAGIC:
                    self.stun_response(packet)
                    continue
                self.metrics['udp_packets'] += 1
                with self.lock:
                    value = self.frames.receive(packet) if self.frames else None
                    if not value:
                        continue
                    self.metrics['udp_received'] += len(packet)
                    self.last_contact = time.time()
                    kind = value.get('kind')
                    if kind == 'probe':
                        self.send(dict(kind='probe_ack'), [address])
                    elif kind == 'snapshot' and not self.host:
                        frame = value.get('frame')
                        if not isinstance(frame, dict) or not isinstance(frame.get('tick'), (int, float)) or not isinstance(frame.get('entities'), list):
                            continue
                        self.address = address
                        if not self.snapshot or frame['tick'] > self.snapshot['tick']:
                            self.snapshot = frame
                            self.last_frame = time.time()
                            self.metrics['direct_frames'] += 1
                        self.send(dict(kind='snapshot_ack', tick=frame['tick']), [address])
                    elif kind == 'snapshot_ack' and self.host:
                        sent = self.sent_at.get(value.get('tick'))
                        if sent and time.time()-sent < .35:
                            self.address = address
                            self.last_ack = time.time()
                            self.metrics['p2p_rtt_ms'] = (time.time()-sent)*1000
                            self.metrics['direct_frames'] += 1
            except socket.timeout:
                pass
            except Exception as error:
                if not self.running:
                    return
                self.metrics['receive_error'] = type(error).__name__

    def stun_response(self, packet):
        if len(packet) < 20:
            return
        kind, size, cookie = struct.unpack('!HHI', packet[:8])
        tx = packet[8:20]
        if kind != 0x101 or cookie != 0x2112a442 or tx not in self.stun_transactions or len(packet) != 20 + size:
            return
        offset = 20
        while offset + 4 <= len(packet):
            attr, length = struct.unpack('!HH', packet[offset:offset+4])
            data = packet[offset+4:offset+4+length]
            offset += 4 + ((length + 3)//4)*4
            if attr == 0x20 and len(data) == 8 and bytearray(data)[1] == 1:
                port, ip = struct.unpack('!HI', data[2:])
                endpoint = [socket.inet_ntoa(struct.pack('!I', ip ^ cookie)), port ^ (cookie >> 16)]
                with self.lock:
                    if endpoint not in self.candidates and len(self.candidates) < 4:
                        self.candidates.append(endpoint)

    def discover(self):
        try:
            import urllib2 as http
        except ImportError:
            import urllib.request as http
        try:
            from urlparse import urlsplit
        except ImportError:
            from urllib.parse import urlsplit
        try:
            route = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            route.connect((urlsplit(self.config['url']).hostname, 18765))
            self.candidates.append([route.getsockname()[0], self.sock.getsockname()[1]])
            route.close()
        except socket.error:
            pass
        round_no = 0
        while self.running:
            try:
                if round_no % 10 == 0:
                    # Binding requests contain only a random transaction ID.
                    self.stun_transactions = {}
                    for host in ('stun.l.google.com', 'stun1.l.google.com'):
                        tx = os.urandom(12)
                        self.stun_transactions[tx] = time.time()
                        self.sock.sendto(struct.pack('!HHI', 1, 0, 0x2112a442) + tx, (host, 19302))
                data = json.dumps(dict(match_id=self.config['match_id'], candidates=list(self.candidates))).encode('utf8')
                request = http.Request(self.config['url'] + '/api/battle/peer', data,
                    {'Content-Type': 'application/json', 'Cookie': 'local_session=' + self.config['session']})
                response = http.urlopen(request, timeout=2)
                try:
                    result = json.loads(response.read(4096))
                finally:
                    response.close()
                with self.lock:
                    if not self.frames:
                        key = (result['key'] + self.config['match_id']).encode('ascii')
                        self.frames = Frames(key, self.remote)
                    self.targets = result['candidates']
                    self.metrics['candidates'] = len(self.candidates)
                    self.metrics['peer_candidates'] = len(self.targets)
                self.send(dict(kind='probe'))
            except Exception:
                pass
            round_no += 1
            for _ in range(10):
                if not self.running:
                    return
                time.sleep(.1)


UDPPeer = Peer


def enable():
    return  # P2P_DISABLED: retained implementation is inactive
    import local_battle_sync as battle
    if getattr(battle, '_peer_enabled', False):
        return
    battle._peer_enabled = True
    original = battle.BattleConnection

    class Connection(original):
        def __init__(self, config):
            original.__init__(self, config)
            self.config, self.peer = config, None

        def exchange(self, payload):
            if self.peer is None or not self.peer.running:
                try:
                    self.peer = Peer(self.config)
                except Exception:
                    return original.exchange(self, payload)
            peer = self.peer
            data = dict(payload)
            frame = data.get('snapshot')
            if frame:
                peer.publish(frame)
                if peer.healthy():
                    del data['snapshot']
                else:
                    peer.metrics['relay_frames'] += 1
            result, sent, received = original.exchange(self, data)
            if not peer.host and peer.healthy() and result.get('status') != 'aborted':
                direct = peer.snapshot
                relayed = result.get('snapshot')
                if (direct and direct['tick'] > payload.get('snapshot_tick', 0)
                        and (not relayed or direct['tick'] > relayed['tick'])):
                    result['snapshot'] = direct
            peer.metrics['route'] = ('turn-state' if peer.metrics.get('ice_route') == 'turn' else 'p2p-state') if peer.healthy() else 'relay'
            return result, sent, received

        def close(self):
            original.close(self)
            if self.peer:
                self.peer.close()

    battle.BattleConnection = Connection
    old_status = battle.HeroSync.write_status
    def status(sync):
        peer = ACTIVE.get(sync.config['match_id'])
        if peer:
            sync.network.update(peer.metrics)
        return old_status(sync)
    battle.HeroSync.write_status = status
    old_label = battle.HeroSync.update_network_label
    def label(sync):
        old_label(sync)
        node = getattr(sync, 'network_label', None)
        if node and sync.connected:
            text = u'P2P状态直连' if sync.network.get('route') == 'p2p-state' else u'服务器中转'
            node.setString((text + u' | 可靠通道 %.0fms' % sync.network.get('rtt_ms', 0)).encode('utf8'))
    battle.HeroSync.update_network_label = label
