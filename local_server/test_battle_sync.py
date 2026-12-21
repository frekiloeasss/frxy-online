import unittest
import tempfile
from pathlib import Path
from battle_sync import BattleSync, SyncError
from rooms import Rooms, RoomError


class BattleSyncTests(unittest.TestCase):
    def test_surrender_intent_delivery_and_host_authority(self):
        command = dict(seq=1, kind='surrender')
        self.call(2, commands=[command])
        self.assertEqual(self.call(1)['commands'], [command])
        self.call(2, commands=[command])
        self.assertEqual(self.call(1)['commands'], [command])
        with self.assertRaises(SyncError):
            self.call(2, events=[self.event(1, 'outcome')])
        verdict = dict(seq=1, kind='outcome', actor=1, data={'winner':2,'result':{}})
        self.call(1, ack_input=1, events=[verdict])
        self.assertEqual(self.call(2, ack_event=1)['status'], 'completed')
        self.assertEqual(self.call(1)['status'], 'completed')

    def setUp(self):
        self.now = 0
        self.rooms = Rooms(clock=lambda: self.now)
        roles = [dict(user_id=i, num_id=10000+i, nickname=str(i), display_hero=19+i,
                      heroes=[20, 21]) for i in (1, 2)]
        room = self.rooms.create(roles[0])
        room = self.rooms.join(roles[1], room['code'])
        room = self.rooms.ready(1, True, room['revision'])
        room = self.rooms.ready(2, True, room['revision'])
        self.mid = room['match']['id']
        self.sync = BattleSync(self.rooms, clock=lambda: self.now)

    def call(self, uid, **values):
        return self.sync.exchange(uid, dict(match_id=self.mid, bound=True,
                                           adapter='hero-sync-v1', **values))

    def move(self, seq):
        return dict(seq=seq, kind='move', direction=[1, 0, 0])

    def event(self, seq, kind='spawn'):
        return dict(seq=seq, kind=kind, actor=11, data={'winner': 1} if kind == 'outcome' else {})

    def test_event_delivery_retry_and_ack(self):
        batch = [self.event(i) for i in range(1, 20)]
        self.call(1, events=batch)
        self.call(1, events=batch)
        self.assertEqual(self.call(2)['events'], batch[:16])
        self.assertEqual(self.call(2, ack_event=16)['events'], batch[16:])
        self.assertEqual(self.call(2, ack_event=19)['events'], [])
        self.assertEqual(self.call(1)['received_event'], 19)

    def test_event_gap_and_bad_snapshot_do_not_partially_commit(self):
        with self.assertRaises(SyncError):
            self.call(1, events=[self.event(1), self.event(3)])
        self.assertEqual(self.call(1)['received_event'], 0)
        with self.assertRaises(SyncError):
            self.call(1, events=[self.event(1)], snapshot={})
        self.assertEqual(self.call(1)['received_event'], 0)

    def test_guest_cannot_publish_verdict_or_forge_event_ack(self):
        with self.assertRaises(SyncError): self.call(2, events=[self.event(1, 'outcome')])
        with self.assertRaises(SyncError): self.call(2, ack_event=1)
        with self.assertRaises(SyncError): self.call(1, ack_event=0)
        self.assertIsNone(self.call(1)['outcome'])

    def test_state_events_are_host_only_and_method_names_are_not_executable(self):
        event = self.event(1, 'state_add')
        with self.assertRaises(SyncError): self.call(2, events=[event])
        self.call(1, events=[event])
        self.assertEqual(self.call(2)['events'], [event])
        with self.assertRaises(SyncError): self.call(1, events=[self.event(2, '__getattribute__')])

    def test_outcome_is_terminal_and_retry_is_idempotent(self):
        verdict = self.event(1, 'outcome')
        self.call(1, events=[verdict])
        self.call(1, events=[verdict])
        self.assertEqual(self.call(2)['events'], [verdict])
        with self.assertRaises(SyncError): self.call(1, events=[self.event(2)])
        self.call(2, ack_event=1)
        self.assertEqual(self.call(2)['outcome'], verdict)
        self.assertEqual(self.call(2)['events'], [])

    def test_completed_match_requires_guest_ack_and_survives_peer_exit(self):
        verdict = self.event(1, 'outcome')
        self.call(1, events=[verdict])
        self.assertEqual(self.call(2)['status'], 'active')
        self.assertEqual(self.call(2, ack_event=1)['status'], 'completed')
        self.now = 120
        self.assertEqual(self.call(1)['status'], 'completed')
        self.assertEqual(self.call(2)['outcome'], verdict)

    def test_invalid_event_data_is_rejected(self):
        for data in (float('nan'), 'x' * 4097, {'x': object()}):
            event = self.event(1)
            event['data'] = data
            with self.assertRaises(SyncError): self.call(1, events=[event])
        verdict = self.event(1, 'outcome')
        verdict['data']['winner'] = True
        with self.assertRaises(SyncError): self.call(1, events=[verdict])
        self.assertEqual(self.call(1)['received_event'], 0)

    def test_native_nested_maps_and_snapshot_skill_levels(self):
        nested = 7
        for _ in range(24):
            nested = {'$map': [['key', nested]]}
        event = self.event(1)
        event['data'] = nested
        self.call(1, events=[event])
        self.assertEqual(self.call(2)['events'][0]['data'], nested)
        frame = dict(tick=1, game_time=0, event_seq=1, entities=[dict(id=11,
            hero_id=35, camp=2, position=[0,0,0], yaw=0, skills={'2': 1})])
        self.call(1, snapshot=frame)
        self.assertEqual(self.call(2)['snapshot'], frame)
        frame['entities'][0]['skills'] = {'__dict__': 1}
        with self.assertRaises(SyncError): self.call(1, snapshot=frame)

    def test_optional_maximum_hp_reaches_replica(self):
        entity = dict(id=11, hero_id=11207, camp=3, position=[0, 0, 0],
                      yaw=0, hp=1272, mhp=4320)
        frame = dict(tick=1, game_time=0, entities=[entity])
        self.call(1, snapshot=frame)
        self.assertEqual(self.call(2)['snapshot'], frame)
        for invalid in (0, -1, True, float('nan')):
            entity['mhp'] = invalid
            with self.assertRaises(SyncError):
                self.call(1, snapshot=frame)
        self.assertEqual(self.call(2)['snapshot']['entities'][0]['mhp'], 4320)

    def test_retry_delivery_and_authoritative_ack(self):
        self.call(1)
        guest = self.call(2, commands=[self.move(1)])
        self.assertTrue(guest['control_sync_connected'])
        self.call(2, commands=[self.move(1)])
        self.assertEqual(len(self.call(1)['commands']), 1)
        self.assertEqual(self.call(1, ack_input=1)['commands'], [])
        self.assertEqual(self.call(2)['acked_input'], 1)

    def test_invalid_batch_is_atomic(self):
        with self.assertRaises(SyncError):
            self.call(2, commands=[self.move(1), self.move(3)])
        self.assertEqual(self.call(2)['received_input'], 0)
        bad = self.move(1)
        bad['direction'] = [float('nan'), 0, 0]
        with self.assertRaises(SyncError): self.call(2, commands=[bad])
        self.assertEqual(self.call(1)['commands'], [])

    def test_host_only_snapshot_and_input_ownership(self):
        frame = dict(tick=1, game_time=0, entities=[dict(id=1, hero_id=20, camp=1,
                           position=[0, 10, 0], yaw=0, hp=500)])
        with self.assertRaises(SyncError): self.call(2, snapshot=frame)
        with self.assertRaises(SyncError): self.call(1, commands=[self.move(1)])
        self.call(1, snapshot=frame)
        received = self.call(2)['snapshot']
        self.assertEqual(received, frame)
        received['entities'][0]['hp'] = 1
        self.assertEqual(self.call(2)['snapshot']['entities'][0]['hp'], 500)

    def test_disconnect_pauses_then_aborts_without_offline_fallback(self):
        self.call(1)
        self.call(2)
        self.now = 3
        self.assertEqual(self.call(1)['status'], 'paused')
        self.now = 16
        self.assertEqual(self.call(1)['status'], 'paused')
        self.now = 64
        self.assertEqual(self.call(1)['status'], 'aborted')
        self.assertEqual(self.call(2)['status'], 'aborted')

    def test_foreign_account_and_left_room_cannot_exchange(self):
        with self.assertRaises(RoomError): self.call(3)
        self.call(1)
        self.rooms.leave(2)
        with self.assertRaises(SyncError): self.call(1)
        with self.assertRaises(RoomError): self.call(2)

    def test_queue_backpressure_preserves_commands(self):
        for first in range(1, 257, 32):
            self.call(2, commands=[self.move(i) for i in range(first, first+32)])
        with self.assertRaises(SyncError): self.call(2, commands=[self.move(257)])
        self.assertEqual(len(self.call(1)['commands']), 256)

    def test_http_session_and_origin_are_required(self):
        from server import create_app
        with tempfile.TemporaryDirectory() as folder:
            app = create_app(Path(folder) / 'accounts.sqlite3')
            client = app.test_client()
            self.assertEqual(client.post('/api/battle/exchange', json={}).status_code, 401)
            credentials = dict(username='sync_tester', password='test-only-password')
            client.post('/api/register', json=credentials)
            client.post('/api/login', json=credentials)
            self.assertEqual(client.post('/api/battle/exchange', json={},
                headers={'Origin': 'https://example.invalid'}).status_code, 403)
            self.assertEqual(client.post('/api/battle/exchange', json={}).status_code, 409)
            client.post('/api/logout', json={})
            self.assertEqual(client.post('/api/battle/exchange', json={}).status_code, 401)


if __name__ == '__main__': unittest.main()
