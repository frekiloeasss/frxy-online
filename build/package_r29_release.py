"""Candidate R29 APK packager with an exact bundle-only script-loader patch.

The established packager is imported unchanged for signing, alignment, manifest,
NPK and payload validation. This candidate permits one additional changed ZIP
entry: assets/neox.xml, limited to removing its Documents script-loader line. It does
not install an APK, remove Documents files or change account data.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORKSPACE = ROOT.parent
LEGACY = HERE / 'package_latency_release.py'
SPEC = importlib.util.spec_from_file_location('r29_legacy_apk_packager', LEGACY)
legacy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(legacy)
ORIGINAL_VERIFY = legacy.verify_payloads
NEOX_ENTRY = 'assets/neox.xml'
NEOX_BASE_SHA256 = 'e439faec0d14438817dfb1046e181b0bdf7e86e7590f6d7474720b7c97683ff4'
DOC_LINE = b"\t\t\t<loader name='npk' opener='os' root='%DOC_DIR%\\script' depth = '0'/> \r\n"
ASSET_LINE = b"\t\t\t<loader name='npk' opener='asset' root='script' depth = '0'/> \r\n"


def sha(value):
    return hashlib.sha256(value).hexdigest()


def bundle_only_neox(original):
    if sha(original) != NEOX_BASE_SHA256:
        raise legacy.PackageError('Base neox.xml differs from the reviewed R18 loader configuration.')
    before, after = DOC_LINE + ASSET_LINE, ASSET_LINE
    if original.count(before) != 1:
        raise legacy.PackageError('The exact original script-loader pair is not unique.')
    result = original.replace(before, after, 1)
    tree = ET.fromstring(result)
    script = [e for e in tree.findall('./filesystems/filesystem') if e.get('name') == 'script']
    expected = [dict(name='npk', opener='asset', root='script', depth='0')]
    if len(script) != 1 or [e.attrib for e in script[0]] != expected:
        raise legacy.PackageError('Bundle-only script-loader semantic validation failed.')
    if result.replace(after, before, 1) != original:
        raise legacy.PackageError('Unexpected neox.xml change outside the Documents script-loader removal.')
    return result


def loader_policy():
    with zipfile.ZipFile(legacy.BASE_APK) as source:
        original = source.read(NEOX_ENTRY)
    updated = bundle_only_neox(original)
    return dict(entry=NEOX_ENTRY, before_sha256=sha(original), after_sha256=sha(updated),
        bytes_before=len(original), bytes_after=len(updated),
        only_change='Remove only the Documents script-loader line; the script filesystem has one APK asset loader.',
        documents_files_deleted=False, manifest_changed=False,
        consequence='The script filesystem mounts only the APK asset; Documents/script.npk is preserved but unmounted.',
        native_install_verification='required; the earlier two-loader asset-first order failed the stale-overlay runtime challenge')


def write_unsigned(npk, destination):
    with zipfile.ZipFile(legacy.BASE_APK) as source:
        expected = legacy.inventory(source)
        names = [e.filename for e in source.infolist()]
        if names.count(legacy.NPK_ENTRY) != 1 or names.count(NEOX_ENTRY) != 1:
            raise legacy.PackageError('Base APK must contain exactly one script.npk and one neox.xml.')
        original_neox = source.read(NEOX_ENTRY)
        updated_neox = bundle_only_neox(original_neox)
        neox_info = source.getinfo(NEOX_ENTRY)
        expected[NEOX_ENTRY] = (len(updated_neox), zlib.crc32(updated_neox), neox_info.compress_type)
        manifest = source.read('AndroidManifest.xml')
        with zipfile.ZipFile(destination, 'w', allowZip64=True) as target:
            target.comment = source.comment
            for entry in source.infolist():
                if legacy.is_signature(entry.filename):
                    continue
                retained = copy.copy(entry)
                retained.extra = b''
                if entry.filename == legacy.NPK_ENTRY:
                    retained.compress_type = zipfile.ZIP_STORED
                    retained.file_size = npk.stat().st_size
                    with npk.open('rb') as original, target.open(retained, 'w') as output:
                        shutil.copyfileobj(original, output, legacy.BUFFER)
                elif entry.filename == NEOX_ENTRY:
                    target.writestr(retained, updated_neox)
                else:
                    with source.open(entry) as original, target.open(retained, 'w') as output:
                        shutil.copyfileobj(original, output, legacy.BUFFER)
    return expected, manifest


def verify_payloads(apk, expected, manifest, expected_npk_hash):
    ORIGINAL_VERIFY(apk, expected, manifest, expected_npk_hash)
    with zipfile.ZipFile(legacy.BASE_APK) as source, zipfile.ZipFile(apk) as final:
        before, after = source.read(NEOX_ENTRY), final.read(NEOX_ENTRY)
        if after != bundle_only_neox(before):
            raise legacy.PackageError('Final neox.xml is not the exact reviewed bundle-only loader patch.')
        expected_unchanged = legacy.inventory(source)
        actual_unchanged = legacy.inventory(final)
        expected_unchanged.pop(NEOX_ENTRY)
        actual_unchanged.pop(NEOX_ENTRY)
        if expected_unchanged != actual_unchanged:
            raise legacy.PackageError('A payload outside script.npk/neox.xml changed.')


def package(npk, output):
    npk = Path(npk).resolve(strict=True)
    manifest = json.loads(npk.with_suffix('.manifest.json').read_text(encoding='utf8'))
    if (manifest.get('observer') is not False or manifest.get('performance_probe_added') is not False
            or manifest.get('sha256') != legacy.sha256(npk)
            or not manifest.get('checks') or not all(value is True for value in manifest['checks'].values())):
        raise legacy.PackageError('Require a matching final NPK manifest with no observer/probe and passing checks.')
    policy = loader_policy()
    previous_write, previous_verify = legacy.write_unsigned, legacy.verify_payloads
    try:
        legacy.write_unsigned, legacy.verify_payloads = write_unsigned, verify_payloads
        report = legacy.package(npk, output)
    finally:
        legacy.write_unsigned, legacy.verify_payloads = previous_write, previous_verify
    report['allowed_changed_payload_entries'] = [legacy.NPK_ENTRY, NEOX_ENTRY]
    report['loader_policy'] = policy
    report['checks'].update(neox_exact_bundle_only_loader_patch_verified=True,
        every_other_payload_inventory_crc_size_compression_preserved=True)
    report['packager'] = str(Path(__file__).resolve())
    report['packager_sha256'] = legacy.sha256(Path(__file__).resolve())
    report['legacy_packager_sha256'] = legacy.sha256(LEGACY)
    report_path = Path(report['build_directory']) / 'r29-release-report.json'
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps(dict(output=report['output'], sha256=report['sha256'],
        report=str(report_path), script_loader='bundle-only'), ensure_ascii=False), flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--npk', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--inspect-loader', action='store_true')
    args = parser.parse_args()
    if args.inspect_loader:
        print(json.dumps(loader_policy(), ensure_ascii=False, indent=2))
        return
    if args.npk is None or args.output is None:
        parser.error('--npk and --output are required for packaging')
    try:
        package(args.npk, args.output)
    except Exception as error:
        print('R29 packaging stopped: %s' % error, file=sys.stderr)
        raise SystemExit(1)


if __name__ == '__main__':
    main()
