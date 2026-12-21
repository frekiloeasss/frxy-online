import unittest
from rooms import Rooms, RoomError
from battle_sync import SyncError
from peer_signaling import PeerSignaling


def role(uid, hero):
    return dict(user_id=uid, num_id=10000+uid, nickname='test', display_hero=hero, heroes=[19, 35, 40])


class Signaling(unittest.TestCase):
    def setUp(self):
        self.rooms = Rooms()
        room = self.rooms.create(role(1, 19), 'together')
        room = self.rooms.join(role(2, 35), room['code'])
        room = self.rooms.ready(1, True, room['revision'])
        room = self.rooms.ready(2, True, room['revision'])
        self.mid = room['match']['id']
        self.peers = PeerSignaling(self.rooms)

    def test_same_match_key_and_candidates(self):
        first = self.peers.exchange(1, dict(match_id=self.mid, candidates=[['192.168.2.10', 40000]]))
        second = self.peers.exchange(2, dict(match_id=self.mid, candidates=[['192.168.2.11', 40001]]))
        self.assertEqual(first['key'], second['key'])
        self.assertEqual(second['candidates'], [['192.168.2.10', 40000]])
        with self.assertRaises((RoomError, SyncError)):
            self.peers.exchange(3, dict(match_id=self.mid))
        with self.assertRaises(SyncError):
            self.peers.exchange(1, dict(match_id='stale'))
        self.rooms.leave(2)
        with self.assertRaises((RoomError, SyncError)):
            self.peers.exchange(2, dict(match_id=self.mid))

    def test_reject_broadcast_and_invalid_endpoints(self):
        for candidate in [['255.255.255.255', 1234], ['127.0.0.1', 1234], ['224.0.0.1', 1234], ['169.254.1.1', 1234], ['192.168.2.1', 80], ['bad', 1234]]:
            with self.assertRaises(SyncError):
                self.peers.exchange(1, dict(match_id=self.mid, candidates=[candidate]))


if __name__ == '__main__':
    unittest.main()
