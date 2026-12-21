"""Bounded, idempotent ICE signaling for authenticated members of a live match."""
import time

from battle_sync import SyncError


class RTCSignaling:
    def __init__(self, rooms, secret=None, turn_host=None, clock=time.time):
        self.rooms = rooms
        self.clock = clock
        self.matches = {}

    def exchange(self, uid, body):
        with self.rooms.lock:
            room = self.rooms.state(uid)
            match = room.get('match')
            if not match or body.get('match_id') != match['id']:
                raise SyncError('unknown or stale match')
            messages = body.get('messages', [])
            ack = body.get('ack', 0)
            if type(ack) is not int or ack < 0 or not isinstance(messages, list) or len(messages) > 32:
                raise SyncError('invalid signaling batch')
            live = {r['match']['id'] for r in self.rooms.rooms.values() if r.get('match')}
            self.matches = {k: v for k, v in self.matches.items() if k in live}
            state = self.matches.setdefault(match['id'], {})
            mine = state.setdefault(uid, dict(seq=0, messages=[]))
            peer = next((v for k, v in state.items() if k != uid), dict(seq=0, messages=[]))
            if ack > peer['seq']:
                raise SyncError('invalid signaling acknowledgement')
            pending = []
            seq = mine['seq']
            for message in messages:
                if not isinstance(message, dict) or type(message.get('seq')) is not int:
                    raise SyncError('invalid signaling message')
                number = message['seq']
                if number <= seq:
                    continue
                if number != seq + 1:
                    raise SyncError('signaling sequence gap')
                kind, value = message.get('kind'), message.get('value')
                if kind not in ('offer', 'answer', 'candidate') or not isinstance(value, str):
                    raise SyncError('invalid signaling payload')
                if len(value.encode('utf-8')) > (16384 if kind != 'candidate' else 2048):
                    raise SyncError('signaling payload too large')
                pending.append(dict(seq=number, kind=kind, value=value))
                seq = number
            if len(mine['messages']) + len(pending) > 128:
                raise SyncError('signaling queue full')
            # Validate the complete request before advancing either acknowledgement.
            mine['seq'] = seq
            mine['messages'].extend(pending)
            peer['messages'][:] = [m for m in peer['messages'] if m['seq'] > ack]
            return dict(match_id=match['id'], accepted=seq, messages=list(peer['messages']),
                        stun='stun:stun.l.google.com:19302', turn_enabled=False)
