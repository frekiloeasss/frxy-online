"""Authenticated server rooms and the actual shipped TCP exchange path."""
import importlib.util
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from battle_http import BattleRequestHandler
from game_store import GameStore
from rooms import Rooms, RoomError
from server import create_app
from werkzeug.serving import make_server


def role(uid, hero=19):
    return dict(user_id=uid, num_id=10000+uid, nickname='direct%d' % uid,
                display_hero=hero, heroes=[19, 35, 40],
                equipped_skins={19: 19002}, skins=[dict(hero_id=19, fashion_id=19002)])


class DirectRoomTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.rooms = Rooms(clock=lambda: self.now)

    def pair(self):
        r = self.rooms.create(role(1), 'together', True, 'server')
        self.assertEqual(len(r['code']), 4)
        self.assertNotEqual(r['code'][0], '0')
        return self.rooms.join(role(2), r['code'])

    def test_join_starts_one_countdown_and_keeps_skins_and_lanes(self):
        r = self.pair()
        self.assertEqual(r['selection_remaining_ms'], 30000)
        self.now = 10
        retry = self.rooms.join(role(2), r['code'])
        self.assertEqual(retry['selection_remaining_ms'], 20000)
        self.rooms.select(role(2), 40, 0)
        self.rooms.lane(1, 'mid', retry['revision'])
        self.now = 30
        a, b = self.rooms.state(1), self.rooms.state(2)
        self.assertEqual(a['phase'], 'loading')
        self.assertEqual(a['match'], b['match'])
        self.assertEqual(a['match']['transport'], 'server')
        self.assertEqual(a['match']['humans'][0]['fashion_id'], 19002)
        self.assertEqual(sorted(p['road'] for p in a['match']['lineup'] if p['camp'] == 1), [1,2,3,4,5])
        self.assertFalse(any(k in a['match'] for k in ('peer_key', 'host_peer_ip')))

    def test_leave_cancels_selection_and_new_join_gets_new_deadline(self):
        r = self.pair()
        self.now = 12
        self.rooms.leave(2)
        self.now = 35
        self.assertEqual(self.rooms.state(1)['phase'], 'waiting')
        r = self.rooms.join(role(3, 40), r['code'])
        self.assertEqual(r['selection_remaining_ms'], 30000)
        self.rooms.leave(1)
        with self.assertRaises(RoomError): self.rooms.state(3)

    def test_foreign_or_unowned_skin_rejected_without_changing_selection(self):
        self.pair()
        for skin in (40001, True, -1, 19003):
            with self.assertRaises(RoomError): self.rooms.select(role(1), 19, skin)
        self.assertEqual(self.rooms.state(1)['players'][1]['fashion_id'], 19002)

    def test_legacy_rooms_keep_explicit_host_start(self):
        r = self.rooms.create(role(1), 'together', True)
        self.assertEqual(self.rooms.join(role(2), r['code'])['phase'], 'waiting')


class DirectWireTests(unittest.TestCase):
    def test_shipped_connection_keeps_full_snapshots_and_reliable_events_on_server(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'test.db'
            app = create_app(path)
            clients = [app.test_client(), app.test_client()]
            uids, tokens = [], []
            for i, client in enumerate(clients):
                credentials = dict(username='direct_test_%d' % i, password='test-password-3175')
                self.assertEqual(client.post('/api/register', json=credentials).status_code, 201)
                self.assertEqual(client.post('/api/login', json=credentials).status_code, 200)
                tokens.append(client.get_cookie('local_session').value)
                uid = client.get('/api/game/profile').json['role']['user_id']
                uids.append(uid)
                GameStore(path).save_heroes(uid, [19,35,40], [19,40][i])
            a,b = clients
            r = a.post('/api/rooms/create', json=dict(native=True,teams='together',transport='server')).json
            r = b.post('/api/rooms/join', json=dict(code=r['code'])).json
            self.assertEqual(r['phase'], 'selecting')
            for client in clients:
                for endpoint in ('peer', 'rtc'):
                    self.assertEqual(client.post('/api/battle/'+endpoint, json={}).status_code, 410)
            app.extensions['local_rooms'].rooms[r['code']]['_selection_deadline'] -= 31
            r = a.get('/api/rooms/state').json
            mid = r['match']['id']
            server = make_server('127.0.0.1', 0, app, threaded=True, request_handler=BattleRequestHandler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            toolpath = Path(__file__).resolve().parents[1]/'tools'
            spec = importlib.util.spec_from_file_location('local_battle_sync', toolpath/'client_battle_sync.py')
            battle = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(battle)
            with patch.dict(sys.modules, local_battle_sync=battle):
                spec = importlib.util.spec_from_file_location('direct_under_test', toolpath/'client_server_direct.py')
                direct = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(direct)
            connections = [direct.ServerConnection(dict(url='http://127.0.0.1:%d' % server.server_port,
                            session=token)) for token in tokens]
            def exchange(index, **body):
                result, sent, received = connections[index].exchange(dict(match_id=mid,
                    bound=True, adapter='hero-sync-v1', **body))
                self.assertGreater(sent, 0)
                self.assertGreater(received, 0)
                return result
            try:
                frame = dict(tick=1, game_time=0, entities=[dict(id=1, hero_id=19,
                    camp=1, position=[0,10,0], yaw=0, hp=500)])
                event = dict(seq=1, kind='spawn', actor=11, data={})
                command = dict(seq=1, kind='move', direction=[1,0,0])
                exchange(0, snapshot=frame, events=[event])
                received = exchange(1, commands=[command])
                self.assertEqual(received['snapshot'], frame)
                self.assertEqual(received['events'], [event])
                self.assertEqual(exchange(0)['commands'], [command])
                exchange(0, ack_input=1)
                self.assertEqual(exchange(1, ack_event=1)['acked_input'], 1)
                for connection in connections:
                    self.assertTrue(connection.persistent)
                    self.assertEqual(connection.connections, 1)
                    self.assertFalse(hasattr(connection, 'peer'))
                b.post('/api/logout', json={})
                with self.assertRaisesRegex(ValueError, '401'): exchange(1)
            finally:
                for connection in connections: connection.close()
                server.shutdown()
                server.server_close()
                thread.join(2)


if __name__ == '__main__': unittest.main()
