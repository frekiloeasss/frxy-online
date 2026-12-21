import concurrent.futures
import tempfile
import unittest
from pathlib import Path

from rooms import Rooms, RoomError
from server import create_app


def role(uid, hero=19):
    return dict(user_id=uid, num_id=10000+uid, nickname='player%d' % uid,
                display_hero=hero, heroes=[19, 35, 40])


class RoomTests(unittest.TestCase):
    def test_native_room_waits_for_host_start_and_keeps_native_code(self):
        room=self.rooms.create(role(1),'together',native=True)
        self.assertEqual(len(room['code']),4)
        room=self.rooms.join(role(2,35),room['code'])
        self.assertEqual(room['phase'],'waiting')
        self.assertIsNone(room['match'])
        with self.assertRaises(RoomError): self.rooms.start(2,room['revision'])
        with self.assertRaises(RoomError): self.rooms.start(1,room['revision']-1)
        room=self.rooms.start(1,room['revision'])
        self.assertEqual(room['phase'],'selecting')
        self.assertEqual(room['selection_remaining_ms'],30000)
        self.rooms.select(role(1),40)
        self.now=29.9
        self.assertEqual(self.rooms.state(2)['phase'],'selecting')
        self.now=30
        room=self.rooms.state(1)
        self.assertEqual(room['phase'],'loading')
        self.assertEqual(room['match'],self.rooms.state(2)['match'])
        self.assertEqual(room['match']['humans'][0]['hero_id'],40)
        self.assertEqual(sum(p['user_id']==0 for p in room['match']['lineup']),8)
        with self.assertRaises(RoomError): self.rooms.start(1,room['revision'])
        with self.assertRaises(RoomError): self.rooms.select(role(1),19)

    def test_native_countdown_aborts_when_guest_leaves(self):
        r=self.rooms.create(role(1),'together',native=True)
        r=self.rooms.join(role(2),r['code'])
        r=self.rooms.start(1,r['revision'])
        self.assertNotEqual(r['players'][1]['hero_id'],r['players'][2]['hero_id'])
        self.rooms.leave(2)
        self.now=31
        r=self.rooms.state(1)
        self.assertEqual(r['phase'],'waiting')
        self.assertIsNone(r['match'])

    def test_server_assigns_identical_complete_coop_lineup(self):
        self.pair('together')
        room = self.rooms.state(1)
        room = self.rooms.ready(1, True, room['revision'])
        room = self.rooms.ready(2, True, room['revision'])
        lineup = room['match']['lineup']
        self.assertEqual(len(lineup), 10)
        self.assertEqual([p['id'] for p in lineup], list(range(1, 11)))
        self.assertEqual(sum(p['user_id'] == 0 for p in lineup), 8)
        self.assertTrue(all(p['camp'] == 1 for p in lineup if p['user_id']))
        for camp in (1, 2):
            team = [p['hero_id'] for p in lineup if p['camp'] == camp]
            self.assertEqual(len(team), 5)
            self.assertEqual(len(set(team)), 5)
        self.assertEqual(lineup, self.rooms.state(2)['match']['lineup'])

    def setUp(self):
        self.now = 0
        self.rooms = Rooms(clock=lambda: self.now)

    def pair(self, teams='opponents'):
        room = self.rooms.create(role(1), teams)
        return self.rooms.join(role(2, 35), room['code'])

    def test_two_clients_get_same_manifest_but_no_fake_battle(self):
        room = self.pair()
        room = self.rooms.ready(1, True, room['revision'])
        room = self.rooms.ready(2, True, room['revision'])
        self.assertEqual(room['phase'], 'loading')
        self.assertEqual(self.rooms.state(1)['match'], self.rooms.state(2)['match'])
        match_id = room['match']['id']
        self.assertEqual(self.rooms.loaded(1, match_id)['phase'], 'loading')
        self.assertEqual(self.rooms.loaded(2, match_id)['phase'], 'awaiting_adapter')
        self.assertFalse(self.rooms.state(1)['battle_connected'])

    def test_stale_ready_and_stale_loading_are_rejected(self):
        room = self.pair()
        self.rooms.select(role(1), 40)
        with self.assertRaises(RoomError): self.rooms.ready(2, True, room['revision'])
        with self.assertRaises(RoomError): self.rooms.loaded(1, 'old')
        with self.assertRaises(RoomError): self.rooms.select(role(1), 9999)

    def test_simultaneous_join_only_allows_one_guest(self):
        code = self.rooms.create(role(1))['code']
        def join(uid):
            try: self.rooms.join(role(uid), code); return True
            except RoomError: return False
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(join, [2, 3])), 1)

    def test_leave_cancels_match_and_host_closes_room(self):
        room = self.pair()
        room = self.rooms.ready(1, True, room['revision'])
        self.rooms.ready(2, True, room['revision'])
        self.rooms.leave(2)
        self.assertIsNone(self.rooms.state(1)['match'])
        self.assertFalse(self.rooms.state(1)['players'][1]['ready'])
        self.rooms.leave(1)
        with self.assertRaises(RoomError): self.rooms.state(1)

    def test_expiry_and_room_isolation(self):
        room = self.pair()
        with self.assertRaises(RoomError): self.rooms.state(3)
        self.now = 901
        with self.assertRaises(RoomError): self.rooms.join(role(3), room['code'])
        self.assertEqual(self.rooms.membership, {})

    def test_same_team_duplicate_hero_rejected(self):
        room = self.pair('together')
        with self.assertRaises(RoomError): self.rooms.select(role(2), 19)
        self.assertEqual(room['players'][1]['camp'], room['players'][2]['camp'])


class RoomHttpTests(unittest.TestCase):
    def test_authenticated_room_flow_and_foreign_user_id(self):
        with tempfile.TemporaryDirectory() as folder:
            app = create_app(Path(folder)/'accounts.db')
            clients = [app.test_client() for _ in range(3)]
            for i, client in enumerate(clients):
                credentials = dict(username='roomuser%d' % i, password='room-test-password')
                self.assertEqual(client.post('/api/register', json=credentials).status_code, 201)
                self.assertEqual(client.post('/api/login', json=credentials).status_code, 200)
            a, b, outsider = clients
            room = a.post('/api/rooms/create', json={}).json
            self.assertEqual(b.post('/api/rooms/join', json={'code':room['code']}).status_code, 200)
            self.assertEqual(outsider.get('/api/rooms/state').status_code, 409)
            b.post('/api/rooms/select', json={'hero_id':35, 'user_id':1})
            room = a.get('/api/rooms/state').json
            self.assertEqual(room['players']['1']['hero_id'], 19)
            self.assertEqual(room['players']['2']['hero_id'], 35)
            room = a.post('/api/rooms/ready', json={'ready':True,'revision':room['revision']}).json
            room = b.post('/api/rooms/ready', json={'ready':True,'revision':room['revision']}).json
            self.assertEqual(room['phase'], 'loading')
            self.assertFalse(room['battle_connected'])
            self.assertEqual(app.test_client().get('/api/rooms/state').status_code, 401)


if __name__ == '__main__': unittest.main()
