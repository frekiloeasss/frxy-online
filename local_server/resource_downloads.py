"""Serve only immutable, audited resource blobs; no filesystem path from clients."""
import json
from pathlib import Path
from flask import abort, send_file


def register_resources(app, root=None):
    root = Path(root or Path(__file__).parent / 'data/resource-downloads')

    def manifest(version):
        if version != 'skins-r7':
            abort(404)
        path = root / version / 'manifest.json'
        if not path.is_file():
            abort(503)
        return path

    @app.get('/resources/<version>/manifest.json')
    def resource_manifest(version):
        return send_file(manifest(version), mimetype='application/json', conditional=True)

    @app.get('/resources/<version>/<digest>.npk')
    def resource_blob(version, digest):
        data = json.loads(manifest(version).read_text(encoding='utf8'))
        if digest not in {entry['sha256'] for entry in data['files']}:
            abort(404)
        return send_file(root / version / (digest + '.npk'),
                         mimetype='application/octet-stream', conditional=True,
                         etag=digest, download_name=digest + '.npk')
