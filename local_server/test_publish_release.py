"""Publisher CLI reply budget matches the frozen native client's actual parser."""
import importlib.util
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

import publish_release as publisher


HERE = Path(__file__).resolve().parent
client_path = HERE.parent/'client/client_online_update.py'
spec = importlib.util.spec_from_file_location('online_update_client_contract', client_path)
client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)


class PublisherBudgetTests(unittest.TestCase):
    def metadata(self, notes='修复联机移动\n支持检查更新'):
        return dict(artifact='frxy-r32', version_code=32, version='R32',
            revision='20261027-r32-online-update', notes=notes, file='frxy-r32.apk',
            sha256='a'*64, size=1955877296, minimum_version_code=1)

    def test_short_notes_fit_and_current_client_accepts_actual_reply(self):
        record = self.metadata()
        budget = publisher.checked_response_budget(record)
        self.assertEqual(budget['client_response_limit'], client.MAX_RESPONSE)
        self.assertLess(budget['max_encoded_response_bytes'], 60000)
        latest = {key:value for key,value in record.items() if key not in ('artifact','file')}
        latest['apk_url'] = '/downloads/client/frxy-r32.apk'
        reply = dict(schema=1, platform='android', channel='stable', current_version_code=31,
            update_available=True, required_update=False, latest=latest)
        wire = (json.dumps(reply, ensure_ascii=True)+'\n').encode('ascii')
        self.assertLess(len(wire), budget['max_encoded_response_bytes'])
        self.assertLess(len(wire), client.MAX_RESPONSE)
        parsed = client.validate_manifest(json.loads(wire.decode()), 'http://127.0.0.1:18765', 31, 'stable')
        self.assertEqual(parsed['version_code'], 32)
        self.assertTrue(parsed['update_available'])

    def test_long_chinese_and_emoji_are_rejected_despite_valid_character_count(self):
        for notes in ('更'*16000, '\U0001f680'*16000, '\x01'*16000):
            with self.subTest(character=repr(notes[0])):
                with self.assertRaisesRegex(publisher.ReleaseError, '60000-byte'):
                    publisher.checked_response_budget(self.metadata(notes))

    def test_long_ascii_within_the_actual_byte_budget_is_allowed(self):
        budget = publisher.checked_response_budget(self.metadata('a'*16000))
        self.assertLess(budget['max_encoded_response_bytes'], 20000)

    def test_oversized_cli_input_is_rejected_before_calling_the_publisher(self):
        with tempfile.TemporaryDirectory(prefix='publish-budget-', dir=HERE) as folder:
            root = Path(folder).resolve()
            root.relative_to(HERE)
            metadata = root/'metadata.json'
            metadata.write_text(json.dumps(self.metadata('更'*16000)), encoding='utf8')
            args = types.SimpleNamespace(root=root/'published', apk=root/'does-not-exist.apk',
                                         metadata=metadata, hardlink=False)
            with patch.object(publisher.argparse.ArgumentParser, 'parse_args', return_value=args), \
                    patch.object(publisher, 'publish_release') as publish:
                with self.assertRaises(publisher.ReleaseError):
                    publisher.main()
                publish.assert_not_called()
            self.assertFalse(args.root.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
