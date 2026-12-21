import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from flask import Flask

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('client_updates_candidate', HERE/'client_updates.py')
updates = importlib.util.module_from_spec(spec)
spec.loader.exec_module(updates)


class ClientUpdatesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='release-fixture-', dir=HERE)
        self.root = Path(self.temp.name).resolve()
        self.root.relative_to(HERE)
        self.releases = self.root/'published'
        self.source = self.root/'source.apk'
        self.payload = b'approved-apk-test-payload\x00\xff'
        self.source.write_bytes(self.payload)
        self.record = dict(artifact='frxy-r30', version_code=30, version='R30',
            revision='20261027-r30-online-update', notes='检测更新\n支持断点下载',
            file='frxy-r30.apk', sha256=hashlib.sha256(self.payload).hexdigest(),
            size=len(self.payload), minimum_version_code=20)
        self.publish()
        self.app = Flask(__name__)
        updates.register_client_updates(self.app, self.releases)
        self.client = self.app.test_client()

    def tearDown(self):
        # TemporaryDirectory has one explicitly checked workspace-contained target.
        self.root.relative_to(HERE)
        self.temp.cleanup()

    def publish(self, **changes):
        record = dict(self.record, **changes)
        return updates.publish_release(self.releases, self.source, record)

    def catalogue(self):
        return json.loads((self.releases/'stable.json').read_text('utf8'))

    def replace_catalogue(self, value):
        stage = self.releases/'next.json'
        stage.write_text(json.dumps(value), encoding='utf8')
        os.replace(stage, self.releases/'stable.json')

    def check(self, version=29, **query):
        return self.client.get('/api/client/update', query_string=dict(version_code=version, **query))

    def test_new_version_returns_only_public_same_origin_metadata(self):
        response = self.check()
        value = response.get_json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['Cache-Control'], 'no-store')
        self.assertEqual(value['schema'], 1)
        self.assertEqual(value['current_version_code'], 29)
        self.assertTrue(value['update_available'])
        self.assertFalse(value['required_update'])
        self.assertEqual(value['latest']['apk_url'], '/downloads/client/frxy-r30.apk')
        self.assertEqual(value['latest']['sha256'], self.record['sha256'])
        self.assertNotIn('file', value['latest'])
        self.assertNotIn(str(self.root), response.get_data(as_text=True))

    def test_current_and_newer_clients_are_not_downgraded(self):
        for version in (30, 31, updates.MAX_VERSION):
            value = self.check(version).get_json()
            self.assertFalse(value['update_available'])
            self.assertFalse(value['required_update'])
        self.assertTrue(self.check(19).get_json()['required_update'])

    def test_optional_query_defaults_and_bad_queries_are_rejected(self):
        self.assertEqual(self.check(platform='android', channel='stable').status_code, 200)
        for query in ({}, {'version_code':'0'}, {'version_code':'-1'}, {'version_code':'01'},
                {'version_code':'1.0'}, {'version_code':'2147483648'}, {'version_code':'true'},
                {'version_code':'29','platform':'ios'}, {'version_code':'29','channel':'preview'},
                {'version_code':'29','path':'accounts.sqlite3'}):
            self.assertEqual(self.client.get('/api/client/update', query_string=query).status_code, 400)
        self.assertEqual(self.client.get('/api/client/update?version_code=29&version_code=30').status_code, 400)

    def test_full_download_and_head_have_exact_bytes_and_no_credentials(self):
        for method in ('get', 'head'):
            with getattr(self.client, method)('/downloads/client/frxy-r30.apk') as response:
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.content_type, 'application/vnd.android.package-archive')
                self.assertEqual(int(response.headers['Content-Length']), len(self.payload))
                self.assertEqual(response.headers['Accept-Ranges'], 'bytes')
                self.assertIn('attachment', response.headers['Content-Disposition'])
                self.assertIn('frxy-r30.apk', response.headers['Content-Disposition'])
                self.assertNotIn('Set-Cookie', response.headers)
                self.assertEqual(response.data, self.payload if method == 'get' else b'')

    def test_byte_ranges_suffix_resume_and_if_range(self):
        cases = [('bytes=2-8', self.payload[2:9], f'bytes 2-8/{len(self.payload)}'),
                 ('bytes=10-', self.payload[10:], f'bytes 10-{len(self.payload)-1}/{len(self.payload)}'),
                 ('bytes=-5', self.payload[-5:], f'bytes {len(self.payload)-5}-{len(self.payload)-1}/{len(self.payload)}')]
        for requested, payload, content_range in cases:
            with self.client.get('/downloads/client/frxy-r30.apk', headers={
                    'Range':requested, 'If-Range':'"'+self.record['sha256']+'"'}) as response:
                self.assertEqual(response.status_code, 206)
                self.assertEqual(response.data, payload)
                self.assertEqual(response.headers['Content-Range'], content_range)
                self.assertEqual(int(response.headers['Content-Length']), len(payload))
        with self.client.get('/downloads/client/frxy-r30.apk', headers={
                'Range':'bytes=2-8', 'If-Range':'"older-digest"'}) as response:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data, self.payload)

    def test_invalid_ranges_are_416_without_file_read(self):
        for value in ('bytes=999999-1000000', 'bytes=8-2', 'bytes=1-2,4-5'):
            with self.client.get('/downloads/client/frxy-r30.apk', headers={'Range':value}) as response:
                self.assertEqual(response.status_code, 416)

    def test_immutable_etag_and_conditional_response(self):
        with self.client.get('/downloads/client/frxy-r30.apk', headers={
                'If-None-Match':'"'+self.record['sha256']+'"'}) as response:
            self.assertEqual(response.status_code, 304)
            self.assertEqual(response.data, b'')

    def test_unknown_and_traversal_routes_cannot_read_other_files(self):
        (self.releases/'private.sqlite3').write_bytes(b'private')
        for route in ('/downloads/client/unknown.apk', '/downloads/client/..apk',
                '/downloads/client/%2e%2e.apk', '/downloads/client/../private.sqlite3',
                '/downloads/client/%2e%2e%2fprivate.sqlite3.apk'):
            response = self.client.get(route)
            self.assertEqual(response.status_code, 404)
            self.assertNotIn(b'private', response.data)

    def test_bad_catalogues_fail_closed_and_do_not_serve_stale_metadata(self):
        self.assertEqual(self.check().status_code, 200)
        original = self.catalogue()
        bad = dict(original, latest='unknown')
        self.replace_catalogue(bad)
        self.assertEqual(self.check().status_code, 503)
        (self.releases/'stable.json').write_text('{broken', encoding='utf8')
        self.assertEqual(self.check().status_code, 503)
        self.assertEqual(self.client.get('/downloads/client/frxy-r30.apk').status_code, 503)
        self.replace_catalogue(original)
        self.assertEqual(self.check().status_code, 200)

    def test_modified_apk_does_not_reuse_cached_digest(self):
        with patch.object(updates, '_sha', wraps=updates._sha) as digest:
            self.assertEqual(self.check().status_code, 200)
            self.assertEqual(self.check().status_code, 200)
            self.assertEqual(digest.call_count, 1)
            path = self.releases/self.record['file']
            path.write_bytes(b'X'*len(self.payload))
            self.assertEqual(self.check().status_code, 503)
            self.assertEqual(self.client.get('/downloads/client/frxy-r30.apk').status_code, 503)
            self.assertGreaterEqual(digest.call_count, 2)

    def test_new_catalogue_publication_takes_effect_and_retains_older_download(self):
        self.assertEqual(self.check().get_json()['latest']['version_code'], 30)
        self.publish(artifact='frxy-r31', file='frxy-r31.apk', version_code=31, version='R31')
        self.assertTrue(self.check(30).get_json()['update_available'])
        self.assertEqual(self.check(30).get_json()['latest']['version_code'], 31)
        with self.client.get('/downloads/client/frxy-r30.apk') as response:
            self.assertEqual(response.status_code, 200)

    def test_manifest_cannot_expose_external_path_or_unapproved_filename(self):
        for field, value in (('file','../source.apk'), ('file','private.sqlite3'),
                ('artifact','../source'), ('version_code',True), ('size',True),
                ('sha256','A'*64), ('minimum_version_code',31)):
            record = dict(self.record, **{field:value})
            with self.assertRaises(updates.ReleaseError):
                updates.validate_record(record)
        outside = self.root/'outside.apk'
        outside.write_bytes(self.payload)
        path = self.releases/self.record['file']
        original_resolve = Path.resolve
        def resolved(candidate, *args, **kwargs):
            if candidate == path:
                return outside
            return original_resolve(candidate, *args, **kwargs)
        # Exercise the resolved-path boundary directly; creating a real
        # Windows symlink would require a privilege unrelated to this service.
        with patch.object(Path, 'resolve', resolved):
            self.assertEqual(self.check().status_code, 503)

    def test_publisher_refuses_wrong_hash_and_existing_release_change(self):
        with self.assertRaises(updates.ReleaseError):
            self.publish(sha256='0'*64)
        with self.assertRaises(updates.ReleaseError):
            self.publish(notes='changed immutable metadata')
        self.assertEqual(self.catalogue()['releases'][0]['notes'], self.record['notes'])

    def test_publisher_cannot_downgrade_or_reuse_version_code(self):
        before = (self.releases/'stable.json').read_bytes()
        for changes in (dict(artifact='older', file='older.apk', version_code=29),
                dict(artifact='other', file='other.apk', version_code=30)):
            with self.assertRaises(updates.ReleaseError):
                self.publish(**changes)
            self.assertEqual((self.releases/'stable.json').read_bytes(), before)

    def test_oversized_catalogue_never_replaces_the_working_manifest(self):
        # Multibyte notes must be bounded by encoded bytes, not character count.
        self.publish(artifact='r31', file='r31.apk', version_code=31, notes='更'*16000)
        before = (self.releases/'stable.json').read_bytes()
        with patch.object(updates, 'MAX_CATALOGUE', len(before)+100):
            with self.assertRaises(updates.ReleaseError):
                self.publish(artifact='r32', file='r32.apk', version_code=32, notes='更'*16000)
        self.assertEqual((self.releases/'stable.json').read_bytes(), before)
        self.assertEqual(self.check().get_json()['latest']['version_code'], 31)

    def test_publisher_verifies_before_exposing_manifest_and_supports_hardlink(self):
        new_root = self.root/'new-release-root'
        with self.assertRaises(updates.ReleaseError):
            updates.publish_release(new_root, self.source, dict(self.record, size=99))
        self.assertFalse((new_root/'stable.json').exists())
        updates.publish_release(new_root, self.source, self.record, hardlink=True)
        self.assertEqual((new_root/self.record['file']).read_bytes(), self.payload)
        self.assertEqual(len(list(new_root.glob('.stage-*'))), 0)

    def test_missing_releases_are_503_without_internal_path_disclosure(self):
        (self.releases/self.record['file']).unlink()
        response = self.check()
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json(), {'error':'release_unavailable'})
        self.assertEqual(response.headers['Retry-After'], '60')


if __name__ == '__main__':
    unittest.main(verbosity=2)
