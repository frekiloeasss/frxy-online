import unittest
from test_peer_signaling import Signaling
from rtc_signaling import RTCSignaling
from battle_sync import SyncError
from rooms import RoomError


class RTC(Signaling):
    def setUp(self):
        super().setUp()
        self.rtc = RTCSignaling(self.rooms, b'x' * 32, '203.0.113.74', clock=lambda: 1000)

    def send(self, uid, **kwargs):
        return self.rtc.exchange(uid, dict(match_id=self.mid, **kwargs))

    def test_retry_delivery_ack_and_auth_scope(self):
        offer = dict(seq=1, kind='offer', value='test SDP')
        self.assertEqual(self.send(1, messages=[offer])['accepted'], 1)
        self.send(1, messages=[offer])
        self.assertEqual(self.send(2)['messages'], [offer])
        self.assertEqual(self.send(2, ack=1)['messages'], [])
        with self.assertRaises((RoomError, SyncError)):
            self.send(3)
        self.rooms.leave(2)
        with self.assertRaises((RoomError, SyncError)):
            self.send(2)

    def test_invalid_batch_does_not_partially_commit(self):
        with self.assertRaises(SyncError):
            self.send(1, messages=[dict(seq=1, kind='offer', value='a'),
                                   dict(seq=3, kind='candidate', value='b')])
        self.assertEqual(self.send(1)['accepted'], 0)
        with self.assertRaises(SyncError):
            self.send(1, ack=99)
        with self.assertRaises(SyncError):
            self.send(1, messages=[dict(seq=1, kind='offer', value='a' * 16385)])

    def test_direct_only_no_turn_credentials(self):
        result = self.send(1)
        self.assertNotIn('turn', result)
        self.assertFalse(result['turn_enabled'])
        self.assertTrue(result['stun'].startswith('stun:'))


if __name__ == '__main__':
    unittest.main()
