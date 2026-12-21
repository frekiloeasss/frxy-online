import importlib.util
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch
from server import create_app
from rooms import Rooms, RoomError

ROOT = Path(__file__).resolve().parents[1]

class ServerOnlyPolicyTests(unittest.TestCase):
    def test_signal_endpoints_disabled_even_for_legacy_accounts_without_room(self):
        with tempfile.TemporaryDirectory() as temp:
            app = create_app(Path(temp)/'test.db')
            client = app.test_client()
            for name in ('peer','rtc'):
                self.assertEqual(client.post('/api/battle/'+name,json={}).status_code,401)
            credentials = {'username':'server_only_test','password':'test-pass-123'}
            self.assertEqual(client.post('/api/register',json=credentials).status_code,201)
            self.assertEqual(client.post('/api/login',json=credentials).status_code,200)
            for name in ('peer','rtc'):
                response = client.post('/api/battle/'+name,json={})
                self.assertEqual(response.status_code,410)
                self.assertEqual(response.json['error'],'P2P_DISABLED')

    def test_auto_is_server_transport_but_preserves_room_start_rules(self):
        rooms = Rooms()
        def role(uid):
            return dict(user_id=uid,num_id=10000+uid,nickname=str(uid),display_hero=19,heroes=[19,35])
        room = rooms.create(role(1),native=True)
        self.assertEqual(room['transport'],'server')
        self.assertEqual(rooms.join(role(2),room['code'])['phase'],'waiting')
        self.assertFalse(any(key.startswith('_') for key in room))
        with self.assertRaises(RoomError):
            rooms.create(role(3),transport='p2p')

    def test_disabled_adapters_cannot_create_network_workers(self):
        modules = {}
        def load(name,filename):
            spec = importlib.util.spec_from_file_location(name,ROOT/'client'/filename)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            modules[name]=mod
            return mod
        peer = load('local_peer_transport','client_peer_transport.py')
        rtc_worker = load('local_rtc_worker','client_rtc_worker.py')
        with patch.dict(sys.modules,modules):
            rtc = load('local_rtc_transport','client_rtc_transport.py')
        with patch('socket.socket',side_effect=AssertionError('socket created')):
            self.assertIsNone(peer.enable())
            self.assertIsNone(rtc.enable())
            for cls,args in ((peer.Peer,({},)),(rtc.Peer,({},)),(rtc_worker.Worker,('fake',))):
                with self.assertRaisesRegex(RuntimeError,'P2P_DISABLED'):
                    cls(*args)
        self.assertFalse(peer.ACTIVE)
        self.assertFalse(rtc.ACTIVE)

if __name__=='__main__':
    unittest.main()
