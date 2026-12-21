"""Protocol/role tests, not a native client gameplay test."""
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

PATH=Path(__file__).resolve().parents[1]/'client/client_battle_sync.py'

class AuthorityClientTests(unittest.TestCase):
    def test_room_owner_and_guest_are_both_input_only(self):
        spec=importlib.util.spec_from_file_location('authority_client_test',PATH)
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        fake=types.SimpleNamespace(avatar=object(),combatOffline=True)
        lineup=[dict(id=1,user_id=1),dict(id=6,user_id=2)]
        with patch.dict(sys.modules,moba=fake):
            for uid in (1,2):
                config=dict(user_id=uid,host=1,lineup=lineup,match_id='test',authority='server-authority-v1')
                sync=module.HeroSync(config)
                self.assertFalse(sync.host)
                body=sync.build_payload()
                self.assertEqual(body['adapter'],'server-authority-v1')
                self.assertIn('commands',body)
                self.assertNotIn('snapshot',body)
                self.assertNotIn('ack_input',body)
            with self.assertRaisesRegex(RuntimeError,'server authority runtime required'):
                module.HeroSync(dict(user_id=1,host=1,lineup=lineup))

if __name__=='__main__':
    unittest.main()
