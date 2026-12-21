"""Read-only Android release metadata and immutable APK downloads.

Only an operator-written catalogue can expose a file. HTTP input never becomes
a filesystem path. The publisher verifies a complete artifact before atomically
publishing the stable catalogue; downloads support standard HTTP byte ranges.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import threading
import uuid

from flask import abort, jsonify, request, send_file


SCHEMA = 1
MAX_VERSION = 2147483647
MAX_CATALOGUE = 256 * 1024
ARTIFACT = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,95}\Z')
DIGEST = re.compile(r'[0-9a-f]{64}\Z')
RECORD_KEYS = frozenset(('artifact', 'version_code', 'version', 'revision',
    'notes', 'file', 'sha256', 'size', 'minimum_version_code'))


class ReleaseError(ValueError):
    pass


def _require(value, message):
    if not value:
        raise ReleaseError(message)


def _positive(value, maximum=MAX_VERSION):
    return type(value) is int and 0 < value <= maximum


def _string(value, maximum):
    return isinstance(value, str) and 0 < len(value) <= maximum and '\x00' not in value


def validate_record(record):
    _require(isinstance(record, dict) and set(record) <= RECORD_KEYS,
             'Unknown release metadata fields')
    _require(RECORD_KEYS - {'minimum_version_code'} <= set(record),
             'Incomplete release metadata')
    record = dict(record)
    record.setdefault('minimum_version_code', 1)
    _require(isinstance(record['artifact'], str) and ARTIFACT.fullmatch(record['artifact'])
             and '..' not in record['artifact'], 'Invalid artifact identifier')
    _require(record['file'] == record['artifact'] + '.apk', 'Invalid APK filename')
    _require(_positive(record['version_code']) and _positive(record['minimum_version_code'])
             and record['minimum_version_code'] <= record['version_code'], 'Invalid version code')
    _require(_string(record['version'], 64) and _string(record['revision'], 128)
             and isinstance(record['notes'], str) and len(record['notes']) <= 16000
             and '\x00' not in record['notes'], 'Invalid release text')
    _require(isinstance(record['sha256'], str) and DIGEST.fullmatch(record['sha256']),
             'Invalid SHA256')
    _require(_positive(record['size'], 16 * 1024 ** 3), 'Invalid APK size')
    return record


def validate_catalogue(data):
    _require(isinstance(data, dict) and set(data) ==
        {'schema', 'platform', 'channel', 'latest', 'releases'}, 'Invalid catalogue shape')
    _require(type(data['schema']) is int and data['schema'] == SCHEMA
             and data['platform'] == 'android' and data['channel'] == 'stable',
             'Unsupported catalogue')
    _require(isinstance(data['releases'], list) and 0 < len(data['releases']) <= 100,
             'Invalid release count')
    records = [validate_record(row) for row in data['releases']]
    identifiers = [row['artifact'] for row in records]
    _require(len(set(identifiers)) == len(identifiers), 'Duplicate artifact')
    _require(len({row['version_code'] for row in records}) == len(records), 'Duplicate version code')
    _require(isinstance(data['latest'], str) and data['latest'] in identifiers, 'Unknown latest release')
    indexed = {row['artifact']: row for row in records}
    _require(indexed[data['latest']]['version_code'] == max(row['version_code'] for row in records),
             'Latest release is not the newest version')
    return dict(data, releases=records), indexed


def _signature(path):
    stat = path.stat()
    return stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino


def _sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


class ReleaseStore:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.lock = threading.RLock()
        self.verified = {}

    def catalogue(self):
        # The small manifest is read afresh. Atomic replacement takes effect on
        # the next request; a broken new manifest cannot leave stale metadata.
        path = self.root / 'stable.json'
        _require(path.resolve(strict=True).parent == self.root and path.is_file(),
                 'Catalogue is outside the release directory')
        _require(path.stat().st_size <= MAX_CATALOGUE, 'Catalogue too large')
        data, records = validate_catalogue(json.loads(path.read_text(encoding='utf-8-sig')))
        return data, records

    def checked_artifact(self, record):
        path = self.root / record['file']
        _require(path.resolve(strict=True).parent == self.root and path.is_file(),
                 'APK is outside the release directory')
        before = _signature(path)
        _require(before[0] == record['size'], 'APK size mismatch')
        with self.lock:
            key = record['artifact']
            expected = (before, record['sha256'])
            if self.verified.get(key) != expected:
                _require(_sha(path) == record['sha256'], 'APK digest mismatch')
                _require(_signature(path) == before, 'APK changed during validation')
                self.verified[key] = expected
        return path


def register_client_updates(app, root=None):
    root = Path(root or Path(__file__).parent/'data/client-releases')
    store = ReleaseStore(root)
    app.extensions['client_updates'] = store

    def unavailable():
        response = jsonify(error='release_unavailable')
        response.status_code = 503
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Retry-After'] = '60'
        return response

    @app.get('/api/client/update')
    def client_update():
        if (set(request.args) - {'platform', 'channel', 'version_code'}
                or any(len(values) != 1 for key, values in request.args.lists())
                or request.args.get('platform', 'android') != 'android'
                or request.args.get('channel', 'stable') != 'stable'):
            return jsonify(error='invalid_update_query'), 400
        value = request.args.get('version_code', '')
        if not re.fullmatch(r'[1-9][0-9]{0,9}', value) or int(value) > MAX_VERSION:
            return jsonify(error='invalid_version_code'), 400
        current = int(value)
        try:
            data, records = store.catalogue()
            latest = records[data['latest']]
            store.checked_artifact(latest)
        except (ReleaseError, OSError, ValueError, TypeError, KeyError):
            return unavailable()
        public = {key: value for key, value in latest.items() if key not in ('file', 'artifact')}
        public['apk_url'] = '/downloads/client/' + latest['artifact'] + '.apk'
        response = jsonify(schema=SCHEMA, platform='android', channel='stable',
            current_version_code=current, update_available=current < latest['version_code'],
            required_update=current < latest['minimum_version_code'], latest=public)
        response.headers['Cache-Control'] = 'no-store'
        return response

    @app.get('/downloads/client/<artifact>.apk')
    def client_apk(artifact):
        if not ARTIFACT.fullmatch(artifact) or '..' in artifact:
            abort(404)
        try:
            data, records = store.catalogue()
            record = records.get(artifact)
            if record is None:
                abort(404)
            path = store.checked_artifact(record)
        except (ReleaseError, OSError, ValueError, TypeError, KeyError):
            return unavailable()
        response = send_file(path, mimetype='application/vnd.android.package-archive',
            as_attachment=True, download_name=record['file'], conditional=True,
            etag=record['sha256'], max_age=0)
        response.headers['Accept-Ranges'] = 'bytes'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        return response


def publish_release(root, apk, metadata, *, hardlink=False):
    """Operator-only publication; not an HTTP endpoint. Existing APKs are immutable."""
    root, apk = Path(root).resolve(), Path(apk).resolve(strict=True)
    record = validate_record(metadata)
    _require(apk.is_file() and apk.suffix.lower() == '.apk', 'Expected an APK file')
    _require(apk.stat().st_size == record['size'] and _sha(apk) == record['sha256'],
             'Source APK differs from the approved metadata')
    root.mkdir(parents=True, exist_ok=True)
    existing = root/'stable.json'
    if existing.exists():
        old, indexed = ReleaseStore(root).catalogue()
    else:
        old, indexed = dict(schema=SCHEMA, platform='android', channel='stable'), {}
    previous = indexed.get(record['artifact'])
    _require(previous is None or previous == record, 'Published artifact metadata is immutable')
    _require(not any(row['version_code'] == record['version_code'] and row['artifact'] != record['artifact']
                     for row in indexed.values()), 'Published version code is immutable')
    _require(not indexed or record['version_code'] >= max(row['version_code'] for row in indexed.values()),
             'Publication cannot downgrade the stable release')
    destination = root/record['file']
    if destination.exists():
        ReleaseStore(root).checked_artifact(record)
    else:
        stage = root/('.stage-'+uuid.uuid4().hex)
        try:
            if hardlink:
                os.link(apk, stage)
            else:
                with apk.open('rb') as source, stage.open('xb') as target:
                    shutil.copyfileobj(source, target, 1024*1024)
                    target.flush()
                    os.fsync(target.fileno())
            _require(stage.stat().st_size == record['size'] and _sha(stage) == record['sha256'],
                     'Staged APK differs from the approved metadata')
            # A unique version ID is published once; no current release file is
            # replaced. The manifest moves only after all bytes are verified.
            os.link(stage, destination)  # Fails rather than overwriting a raced publication.
        finally:
            if stage.exists():
                stage.unlink()
    indexed[record['artifact']] = record
    catalogue = dict(old, latest=record['artifact'],
        releases=sorted(indexed.values(), key=lambda row: row['version_code']))
    catalogue, ignored = validate_catalogue(catalogue)
    encoded = (json.dumps(catalogue, ensure_ascii=False, indent=2)+'\n').encode('utf8')
    _require(len(encoded) <= MAX_CATALOGUE, 'Published catalogue would exceed the reader limit')
    stage_manifest = root/('.stable-'+uuid.uuid4().hex+'.json')
    try:
        with stage_manifest.open('xb') as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(stage_manifest, existing)
    finally:
        if stage_manifest.exists():
            stage_manifest.unlink()
    return catalogue
