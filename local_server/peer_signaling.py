"""Authenticated, match-scoped rendezvous. Battle authority remains unchanged."""
import ipaddress
import secrets
import time


class PeerSignaling:
    def __init__(self, rooms):
        self.rooms = rooms
        self.matches = {}

    def exchange(self, uid, body):
        from battle_sync import SyncError
        with self.rooms.lock:
            room = self.rooms.state(uid)
            match = room.get('match')
            if not match or body.get('match_id') != match['id']:
                raise SyncError('unknown or stale match')
            candidates = body.get('candidates', [])
            if not isinstance(candidates, list) or len(candidates) > 4:
                raise SyncError('invalid candidates')
            parsed = []
            for candidate in candidates:
                if not isinstance(candidate, list) or len(candidate) != 2:
                    raise SyncError('invalid candidate')
                ip, port = candidate
                try:
                    address = ipaddress.IPv4Address(ip)
                except (ValueError, TypeError):
                    raise SyncError('invalid candidate address')
                if address.is_multicast or address.is_unspecified or address.is_loopback or address.is_link_local or str(address) == '255.255.255.255':
                    raise SyncError('invalid candidate address')
                if type(port) is not int or not 1024 <= port <= 65535:
                    raise SyncError('invalid candidate port')
                parsed.append([str(address), port])
            live = {r['match']['id'] for r in self.rooms.rooms.values() if r.get('match')}
            self.matches = {k: v for k, v in self.matches.items() if k in live}
            state = self.matches.setdefault(match['id'], dict(key=secrets.token_hex(32), peers={}))
            state['peers'][uid] = dict(candidates=parsed, seen=time.monotonic())
            peer = next((p for pid, p in state['peers'].items() if pid != uid and time.monotonic()-p['seen'] < 15), {})
            return dict(key=state['key'], candidates=peer.get('candidates', []), match_id=match['id'])
