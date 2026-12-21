"""Independent update admission and async-controller regressions; no engine/IO."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('r30_update_under_test', ROOT/'client_online_update.py')
update = importlib.util.module_from_spec(spec)
spec.loader.exec_module(update)
BASE = 'http://192.0.2.125:18765'


def manifest(code=30, current=29, minimum=1):
    return dict(schema=1, platform='android', channel='stable', current_version_code=current,
        update_available=code > current, required_update=current < minimum,
        latest=dict(version_code=code, minimum_version_code=minimum, version='R%d' % code,
            revision='20261027-r30-final', notes='Online update test',
            apk_url='/downloads/client/r30.apk', sha256='a'*64, size=1955664304))


def parsed(code=30, current=29, minimum=1):
    return update.validate_manifest(manifest(code, current, minimum), BASE, current, 'stable')


class ManifestTests(unittest.TestCase):
    def validate(self, value, current=29):
        return update.validate_manifest(value, BASE, current, 'stable')

    def reject_change(self, key, value, latest=True):
        data = manifest()
        target = data['latest'] if latest else data
        target[key] = value
        with self.assertRaises(ValueError): self.validate(data)

    def test_new_version_has_checked_same_origin_url(self):
        value = parsed()
        self.assertTrue(value['update_available'])
        self.assertFalse(value['required_update'])
        self.assertEqual(value['apk_url'], BASE+'/downloads/client/r30.apk')

    def test_current_and_downgrade_do_not_offer_update(self):
        for code in (29, 28):
            value = parsed(code)
            self.assertFalse(value['update_available'])
            self.assertFalse(value['required_update'])

    def test_required_update_derived_from_minimum_code(self):
        self.assertTrue(parsed(minimum=30)['required_update'])
        self.reject_change('minimum_version_code', 31)

    def test_missing_release_and_fields_refused(self):
        for key in manifest()['latest']:
            data = manifest(); del data['latest'][key]
            with self.subTest(key=key), self.assertRaises(ValueError): self.validate(data)
        data = manifest(); del data['latest']
        with self.assertRaises(ValueError): self.validate(data)

    def test_platform_channel_echo_schema_and_current_must_match(self):
        for key, value in (('schema', True), ('schema', 2), ('platform', 'ios'),
                ('channel', 'preview'), ('current_version_code', True), ('current_version_code', 28)):
            with self.subTest(key=key, value=value): self.reject_change(key, value, False)

    def test_integer_version_fields_reject_bool_float_zero_and_overflow(self):
        for key in ('version_code', 'minimum_version_code'):
            for value in (True, False, 30., 0, -1, 2147483648, '30', None):
                with self.subTest(key=key, value=value): self.reject_change(key, value)

    def test_size_rejects_bool_zero_negative_fraction_and_overflow(self):
        for value in (True, False, 0, -1, 1.5, 16*1024**3+1, '1955664304', None):
            with self.subTest(value=value): self.reject_change('size', value)

    def test_hash_requires_exact_lowercase_sha256(self):
        for value in ('a'*63, 'a'*65, 'A'*64, 'g'*64, 'a'*64+'\n', None):
            with self.subTest(value=repr(value)): self.reject_change('sha256', value)

    def test_metadata_lengths_bounded(self):
        for key, value in (('version', ''), ('version', 'x'*65), ('revision', ''),
                ('revision', 'x'*129), ('notes', 'x'*16001), ('notes', 4)):
            with self.subTest(key=key): self.reject_change(key, value)

    def test_same_origin_absolute_apk_url_allowed(self):
        data = manifest(); data['latest']['apk_url'] = BASE+'/downloads/client/r30.apk'
        self.assertEqual(self.validate(data)['apk_url'], BASE+'/downloads/client/r30.apk')

    def test_foreign_origins_credentials_protocol_relative_and_unsupported_schemes_refused(self):
        for value in ('http://evil.example/downloads/client/r30.apk',
                'https://192.0.2.125:18765/downloads/client/r30.apk',
                '//evil.example/downloads/client/r30.apk',
                'http://user:pass@192.0.2.125:18765/downloads/client/r30.apk',
                'file:///downloads/client/r30.apk', 'javascript:alert(1)'):
            with self.subTest(value=value): self.reject_change('apk_url', value)

    def test_url_must_be_exact_approved_download_path(self):
        for value in ('/downloads/client/../r30.apk', '/downloads/client/%2e%2e.apk',
                '/downloads/client/r30.apk?cookie=x', '/downloads/client/r30.apk#x',
                '/downloads/client/r30.apk\n', '/downloads/client/r30.apk\r',
                '/downloads/client/r30.apk ', '/downloads/client/a/b.apk',
                '/downloads/client/.apk', '/downloads/client/UPPER.APK',
                '/downloads/client/r30.apk/other', '/api/me', 'r30.apk'):
            with self.subTest(value=repr(value)): self.reject_change('apk_url', value)

    def test_documented_protocol_upper_bounds_and_artifact_id_alphabet(self):
        data = manifest(code=2147483647)
        data['latest'].update(size=16*1024**3, notes='x'*16000,
            apk_url='/downloads/client/FRXY-R30_v1.2.apk')
        value = self.validate(data)
        self.assertEqual(value['version_code'], 2147483647)
        self.assertEqual(value['size'], 16*1024**3)
        self.assertTrue(value['apk_url'].endswith('/FRXY-R30_v1.2.apk'))

    def test_inconsistent_or_nonboolean_comparison_flags_refused(self):
        for key in ('update_available', 'required_update'):
            for value in (0, 1, None, 'true', not manifest()[key]):
                with self.subTest(key=key, value=value): self.reject_change(key, value, False)


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.eligible = True
        self.base = BASE
        self.jobs, self.notices, self.offers, self.states = [], [], [], []
        self.controller = update.Updater(29, 'R29', 'stable', lambda: self.base,
            self.jobs.append, lambda: self.eligible, self.notices.append,
            lambda value: self.offers.append(copy.deepcopy(value)), self.states.append)

    def run_job(self, value=None, error=None):
        before = (len(self.notices), len(self.offers), len(self.states))
        job = self.jobs.pop(0)
        with patch.object(update, 'fetch_manifest', return_value=value or parsed(), side_effect=error):
            job()
        self.assertEqual(before, (len(self.notices), len(self.offers), len(self.states)),
            'network worker touched UI/state publisher')

    def test_auto_waits_for_safe_ui_and_only_checks_once(self):
        self.eligible = False
        self.controller.tick(); self.assertEqual(self.jobs, [])
        self.eligible = True
        self.controller.tick(); self.assertEqual(len(self.jobs), 1)
        for _ in range(10): self.controller.tick()
        self.assertEqual(len(self.jobs), 1)
        self.run_job(); self.controller.tick()
        for _ in range(10): self.controller.tick()
        self.assertEqual(len(self.offers), 1)
        self.assertEqual(self.jobs, [])
        self.assertEqual(self.controller.state['requests'], 1)

    def test_manual_current_shows_notice_and_can_be_repeated(self):
        for _ in range(2):
            self.assertTrue(self.controller.check(True))
            self.run_job(parsed(29)); self.controller.tick()
        self.assertEqual(len(self.offers), 0)
        self.assertEqual(self.controller.state['manual_checks'], 2)
        self.assertEqual(self.controller.state['phase'], 'current')
        self.assertEqual(len(self.notices), 4)

    def test_busy_manual_check_does_not_spawn_second_request(self):
        self.assertTrue(self.controller.check())
        self.assertFalse(self.controller.check(True))
        self.assertEqual(len(self.jobs), 1)
        self.assertEqual(self.controller.state['requests'], 1)

    def test_manual_repeat_can_reoffer_previously_dismissed_version(self):
        self.controller.check(); self.run_job(); self.controller.tick()
        self.controller.check(True); self.run_job(); self.controller.tick()
        self.assertEqual(len(self.offers), 2)
        self.assertEqual(self.controller.state['prompts'], 2)

    def test_automatic_retry_does_not_repeat_same_version_dialog(self):
        self.controller.check(); self.run_job(); self.controller.tick()
        self.controller.check(); self.run_job(); self.controller.tick()
        self.assertEqual(len(self.offers), 1)

    def test_worker_failure_is_consumed_on_main_thread_and_manual_retry_works(self):
        self.controller.check(True); self.run_job(error=OSError('unreachable'))
        self.assertTrue(self.controller.busy)
        self.controller.tick()
        self.assertFalse(self.controller.busy)
        self.assertEqual(self.controller.state['error'], 'network')
        self.assertEqual(self.offers, [])
        self.controller.check(True); self.run_job(); self.controller.tick()
        self.assertEqual(len(self.offers), 1)

    def test_invalid_response_failure_has_separate_status(self):
        self.controller.check(); self.run_job(error=ValueError('bad manifest')); self.controller.tick()
        self.assertEqual(self.controller.state['error'], 'invalid_response')
        self.assertEqual(self.offers, [])

    def test_auto_failure_quiet_and_does_not_retry_every_tick(self):
        self.controller.tick(); self.run_job(error=OSError('timeout')); self.controller.tick()
        for _ in range(5): self.controller.tick()
        self.assertEqual(self.notices, [])
        self.assertEqual(self.jobs, [])
        self.assertEqual(self.controller.state['requests'], 1)

    def test_worker_spawn_failure_resets_busy_and_allows_manual_retry(self):
        with patch.object(self.controller, 'spawn', side_effect=RuntimeError('no thread')):
            self.assertFalse(self.controller.check(True))
        self.assertFalse(self.controller.busy)
        self.assertEqual(self.controller.state['error'], 'worker_start')
        self.assertTrue(self.controller.check(True))

    def test_manifest_result_during_battle_defers_dialog_until_lobby(self):
        self.controller.check()
        self.eligible = False
        self.run_job(); self.controller.tick()
        self.assertEqual(self.offers, [])
        self.assertIsNotNone(self.controller.pending)
        self.eligible = True; self.controller.tick()
        self.assertEqual(len(self.offers), 1)

    def test_battle_does_not_start_manual_or_auto_network_work(self):
        self.eligible = False
        self.assertFalse(self.controller.check(True)); self.controller.tick()
        self.assertFalse(self.controller.auto_started)
        self.assertEqual(self.jobs, [])
        self.assertEqual(self.offers, [])

    def test_endpoint_change_while_request_inflight_drops_old_result(self):
        self.controller.check()
        self.base = 'http://127.0.0.1:18765'
        self.run_job(); self.controller.tick()
        self.assertEqual(self.offers, [])
        self.assertEqual(self.controller.state['error'], 'endpoint_changed')
        self.assertFalse(self.controller.busy)

    def test_endpoint_change_while_battle_defers_result_cannot_offer_old_origin(self):
        self.controller.check()
        self.eligible = False
        self.run_job(); self.controller.tick()
        self.assertIsNotNone(self.controller.pending)
        self.base = 'http://127.0.0.1:18765'
        self.eligible = True; self.controller.tick()
        self.assertEqual(self.offers, [])
        self.assertIsNone(self.controller.pending)
        self.assertIsNone(self.controller.latest)
        self.assertEqual(self.controller.state['error'], 'endpoint_changed')
        # A manual check at the newly selected endpoint remains available.
        self.assertTrue(self.controller.check(True))

    def test_invalid_endpoint_never_starts_a_worker(self):
        for value in ('file:///tmp/update', 'http:///host', BASE+'/extra', BASE+'?x=1', BASE+'#x'):
            with self.subTest(base=value):
                self.base = value
                self.assertFalse(self.controller.check(True))
        self.assertEqual(self.jobs, [])

    def test_stale_sequence_result_cannot_clear_current_request_or_offer(self):
        self.controller.check()
        self.controller.sequence += 1
        self.run_job(); self.controller.tick()
        self.assertTrue(self.controller.busy)
        self.assertEqual(self.offers, [])


class MessageTests(unittest.TestCase):
    def test_r40_dialog_uses_bounded_lines(self):
        release = parsed(code=31)
        release.update(version='R31\n显示名称', notes='更新说明\n第二行', revision='internal-revision')
        release['notes'] += '\nthird-line'
        message = update.update_message(release, 30)
        self.assertIn('R30 → R31', message)
        self.assertIn('更新说明\n第二行', message)
        self.assertNotIn('third-line', message)
        self.assertNotIn('internal-revision', message)


class FetchTests(unittest.TestCase):
    def fetch(self, body, final_url=None):
        response = Mock()
        response.geturl.return_value = final_url or BASE+'/api/client/update'
        response.read.side_effect = lambda limit: body[:limit]
        opener = Mock()
        opener.open.return_value = response
        with patch('urllib.request.build_opener', return_value=opener):
            try:
                value = update.fetch_manifest(BASE, 29, 'stable')
            finally:
                response.close.assert_called_once_with()
        return value, response, opener

    def test_fetch_uses_bounded_read_timeout_and_no_credential_header(self):
        value, response, opener = self.fetch(json.dumps(manifest()).encode())
        response.read.assert_called_once_with(update.MAX_RESPONSE+1)
        request = opener.open.call_args.args[0]
        self.assertEqual(opener.open.call_args.kwargs['timeout'], 5)
        self.assertIsNone(request.get_header('Cookie'))
        self.assertEqual(value['version_code'], 30)

    def test_fetch_foreign_redirect_is_refused_and_response_closed(self):
        with self.assertRaises(ValueError):
            self.fetch(json.dumps(manifest()).encode(), 'http://evil.example/api/client/update')

    def test_fetch_oversized_response_is_refused_before_json_parsing(self):
        with self.assertRaisesRegex(ValueError, 'oversized'):
            self.fetch(b'x'*(update.MAX_RESPONSE+1))

    def test_fetch_malformed_json_is_refused_and_response_closed(self):
        with self.assertRaises(ValueError): self.fetch(b'{bad')


if __name__ == '__main__':
    unittest.main()
