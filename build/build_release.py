"""Package the emulator-verified battle fixes as Android stable R40."""
import hashlib
import importlib.util
import json
import struct
from pathlib import Path

from build_test_bundles import HERE, ROOT

REVISION = '20261103-r40-battle-sync'
RELEASE = HERE / 'release'


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    assert not (RELEASE/'publication-report.json').exists(), 'Published R40 is immutable'
    builder = load_module('r40_builder', ROOT/'build/bundle_helpers.py')
    builder.REVISION = REVISION
    raw = (HERE/'script.battle-client.npk').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == '7835feed465d9a4be94abab595f88666f7c1a6d6889047ffa3db84fe8619c06f'
    table = struct.unpack_from('<I', raw, 20)[0]
    _, start, size, *_ = struct.unpack_from('<7I', raw, table+3407*28)
    compiled = builder.decode(raw[start:start+size])
    previous = '20261103-r39-network-diagnostics'
    constants = builder.xdis.unmarshal.load_code(compiled, 62211, code_objects={}).co_consts
    updated_count = 0
    for text in constants:
        if isinstance(text, str) and previous in text:
            updated = text.replace(previous, REVISION).replace('version_code=39', 'version_code=40')
            compiled = builder.replace_const(compiled, text.encode('ascii'), updated.encode('ascii'))
            updated_count += 1
    assert updated_count == 2
    npk = RELEASE/'script.r40-final.npk'
    manifest = builder.emit(raw, compiled, npk, authority='server-authority-v1',
                                  player_host_authority=False, network_diagnostics=True)
    manifest['version_code'] = 40
    npk.with_suffix('.manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf8')
    packager = load_module('r40_packager', ROOT/'build/package_r29_release.py')
    packager.legacy.HERE = HERE
    report = packager.package(npk, RELEASE/'FRXY-4.3.100-online-r40.apk')
    report.update(published=False, version_code=40, revision=REVISION)
    (RELEASE/'package-report.json').write_text(json.dumps(report, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
