import concurrent.futures
import unittest
import tempfile
from pathlib import Path
from lanes import LANES, ROAD, CATALOG
from rooms import Rooms, RoomError

def role(uid, hero=19):
    return dict(user_id=uid, num_id=10000+uid, nickname='test', display_hero=hero, heroes=[19, 20, 35, 40])

class LaneTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.rooms = Rooms(clock=lambda: self.now)
        self.room = self.rooms.create(role(1), 'together', native=True)
        self.room = self.rooms.join(role(2, 35), self.room['code'])

    def pick(self, uid, lane):
        return self.rooms.lane(uid, lane, self.rooms.state(uid)['revision'])

    def test_all_positions_and_native_bot_roles(self):
        self.pick(1, 'mid')
        r = self.pick(2, 'support')
        self.rooms.start(1, r['revision'])
        self.now = 30
        r = self.rooms.state(1)
        self.assertEqual(r['match'], self.rooms.state(2)['match'])
        for camp in (1, 2):
            team = [p for p in r['match']['lineup'] if p['camp'] == camp]
            self.assertEqual({p['lane'] for p in team}, set(LANES))
            self.assertEqual(len({p['hero_id'] for p in team}), 5)
            for p in team:
                self.assertEqual(p['road'], ROAD[p['lane']])
                if not p['user_id']:
                    self.assertEqual(CATALOG[str(p['hero_id'])]['road'], p['road'])
        self.assertEqual(r['players'][1]['lane'], 'mid')
        self.assertEqual(r['players'][2]['lane'], 'support')

    def test_racing_same_lane_accepts_only_one(self):
        revision = self.room['revision']
        def choose(uid):
            try:
                self.rooms.lane(uid, 'mid', revision)
                return True
            except RoomError:
                return False
        with concurrent.futures.ThreadPoolExecutor() as pool:
            self.assertEqual(sum(pool.map(choose, [1, 2])), 1)
        self.assertEqual(sum(p['lane'] == 'mid' for p in self.rooms.state(1)['players'].values()), 1)

    def test_concurrent_different_lanes_do_not_require_reclick(self):
        revision = self.room['revision']
        self.rooms.lane(1, 'mid', revision)
        r = self.rooms.lane(2, 'top', revision)
        self.assertEqual((r['players'][1]['lane'], r['players'][2]['lane']), ('mid', 'top'))
        with self.assertRaises(RoomError):
            self.rooms.lane(1, 'bottom', revision)

    def test_hero_change_does_not_invalidate_swap_consent(self):
        self.pick(1, 'mid')
        r = self.pick(2, 'top')
        r = self.rooms.swap_lane(1, 'request', r['revision'], target=2)
        self.rooms.select(role(1), 40)
        r = self.rooms.swap_lane(2, 'accept', r['revision'], swap_id=r['lane_swap']['id'])
        self.assertEqual(r['players'][1]['lane'], 'top')

    def test_swap_requires_target_consent_and_exact_request(self):
        self.pick(1, 'mid')
        r = self.pick(2, 'top')
        r = self.rooms.swap_lane(1, 'request', r['revision'], target=2)
        token = r['lane_swap']['id']
        self.assertEqual(r['players'][1]['lane'], 'mid')
        with self.assertRaises(RoomError):
            self.rooms.swap_lane(1, 'accept', r['revision'], swap_id=token)
        with self.assertRaises(RoomError):
            self.rooms.swap_lane(2, 'accept', r['revision'], swap_id='old')
        r = self.rooms.swap_lane(2, 'accept', r['revision'], swap_id=token)
        self.assertEqual((r['players'][1]['lane'], r['players'][2]['lane']), ('top', 'mid'))
        self.assertNotIn('lane_swap', r)

    def test_decline_and_position_change_invalidate_swap(self):
        self.pick(1, 'mid')
        r = self.pick(2, 'top')
        r = self.rooms.swap_lane(1, 'request', r['revision'], target=2)
        r = self.rooms.swap_lane(2, 'decline', r['revision'], swap_id=r['lane_swap']['id'])
        self.assertEqual(r['players'][1]['lane'], 'mid')
        r = self.rooms.swap_lane(1, 'request', r['revision'], target=2)
        token = r['lane_swap']['id']
        r = self.pick(1, 'jungle')
        with self.assertRaises(RoomError):
            self.rooms.swap_lane(2, 'accept', r['revision'], swap_id=token)

    def test_unselected_countdown_assigns_distinct_positions(self):
        self.rooms.start(1, self.room['revision'])
        self.now = 30
        r = self.rooms.state(1)
        self.assertNotEqual(r['players'][1]['lane'], r['players'][2]['lane'])
        self.assertTrue(all(p['lane'] in LANES for p in r['match']['lineup']))
        with self.assertRaises(RoomError):
            self.rooms.lane(1, 'mid', r['revision'])

    def test_invalid_lane_and_nonmember_rejected(self):
        for lane in ('invalid', None, [], 1):
            with self.assertRaises(RoomError):
                self.rooms.lane(1, lane, self.room['revision'])
        with self.assertRaises(RoomError):
            self.rooms.lane(999, 'mid', self.room['revision'])

    def test_other_camp_may_choose_same_lane(self):
        rooms = Rooms()
        r = rooms.create(role(3), 'opponents')
        r = rooms.join(role(4, 35), r['code'])
        r = rooms.lane(3, 'mid', r['revision'])
        r = rooms.lane(4, 'mid', r['revision'])
        self.assertEqual(r['players'][4]['lane'], 'mid')

    def test_pending_swap_expires_at_countdown_without_implicit_consent(self):
        self.pick(1, 'mid')
        r = self.pick(2, 'top')
        r = self.rooms.start(1, r['revision'])
        r = self.rooms.swap_lane(1, 'request', r['revision'], target=2)
        token = r['lane_swap']['id']
        self.now = 30
        r = self.rooms.state(1)
        self.assertNotIn('lane_swap', r)
        self.assertEqual(r['players'][1]['lane'], 'mid')
        with self.assertRaises(RoomError):
            self.rooms.swap_lane(2, 'accept', r['revision'], swap_id=token)

    def test_http_lane_identity_comes_from_session(self):
        from server import create_app
        with tempfile.TemporaryDirectory() as folder:
            app = create_app(Path(folder)/'accounts.db')
            a, b = app.test_client(), app.test_client()
            for i, client in enumerate((a, b)):
                creds = dict(username='lane_http%d' % i, password='lane-test-password')
                self.assertEqual(client.post('/api/register', json=creds).status_code, 201)
                self.assertEqual(client.post('/api/login', json=creds).status_code, 200)
            r = a.post('/api/rooms/create', json=dict(teams='together', native=True)).json
            r = b.post('/api/rooms/join', json=dict(code=r['code'])).json
            response = b.post('/api/rooms/lane', json=dict(lane='mid', revision=r['revision'], user_id=1))
            self.assertEqual(response.status_code, 200)
            r = response.json
            self.assertEqual(r['players']['1']['lane'], 'auto')
            self.assertEqual(r['players']['2']['lane'], 'mid')
            self.assertEqual(app.test_client().post('/api/rooms/lane', json={}).status_code, 401)
            self.assertEqual(a.get('/api/rooms/lane').status_code, 405)

if __name__ == '__main__':
    unittest.main()
