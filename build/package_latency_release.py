"""Package an already validated NPK into R18; never regenerate signing keys.

Windows-only. This script does not install an APK or modify project sources.
Run explicitly with --npk and --output after the final device test is accepted.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zipfile

from cryptography import x509
from cryptography.hazmat.primitives import hashes


HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parent.resolve()
PROJECT = WORKSPACE
BASE_APK = PROJECT / 'release/FRXY-4.3.100-online-merged-r18.apk'
TOOL_ROOT = PROJECT / 'artifacts/apk-build'
ANDROID = TOOL_ROOT / 'tools/android-15'
JAVA = TOOL_ROOT / 'tools/jdk-17.0.20.1+1-jre/bin/java.exe'
SIGNER = ANDROID / 'lib/apksigner.jar'
ZIPALIGN = ANDROID / 'zipalign.exe'
KEY = TOOL_ROOT / 'signing/local-test.pk8'
CERTIFICATE = TOOL_ROOT / 'signing/local-test.x509.pem'
EXPECTED_CERTIFICATE = '9577e6707dcf9461fdb7672bf5e5332436f10e52e2d9140a61b7abce6db2bac1'
NPK_ENTRY = 'assets/script.npk'
SIGNATURE_SUFFIXES = ('.MF', '.SF', '.RSA', '.DSA', '.EC')
BUFFER = 1024 * 1024
PROBE_MARKERS = ('_frxy_install_latency_probe_20261024', '_frxy_latency_probe_20261024',
                 'local_latency_profile.json', '_frxy_gc_gil_observer_20261024',
                 'local_latency_gc_profile.json', '_frxy_checkinterval_autorun_20261024',
                 '_frxy_formula_timing_probe_20261024', 'local_formula_diagnostics.json',
                 '_frxy_formula_fixture_20261024', 'local_formula_load_regression.json',
                 '_frxy_motion_ab_install', 'local_motion_ab_profile.json',
                 '_frxy_motion_ab_r25_install', '_frxy_install_r25_spike_native_probe',
                 'local_r25_spike_profile.json', '_frxy_install_r25_formula_diag_probe',
                 'local_r25_formula_diag_profile.json')


class PackageError(RuntimeError):
    pass


def workspace_path(path):
    resolved = Path(path).resolve()
    try:
        resolved.relative_to(WORKSPACE)
    except ValueError:
        raise PackageError('输出和构建目录必须位于当前 workspace。')
    if resolved == WORKSPACE:
        raise PackageError('不能将 workspace 目录本身作为输出文件。')
    return resolved


def output_path(path):
    requested = Path(path)
    if requested.exists() or requested.is_symlink():
        raise PackageError('输出已存在，拒绝覆盖：%s' % requested)
    resolved = workspace_path(requested)
    if resolved.suffix.lower() != '.apk':
        raise PackageError('--output 必须是 .apk 文件。')
    is_reserved = getattr(os.path, 'isreserved', lambda value: False)
    if is_reserved(str(resolved)):
        raise PackageError('输出路径包含 Windows 保留名称。')
    if resolved.exists() or resolved.is_symlink():
        raise PackageError('输出已存在，拒绝覆盖：%s' % resolved)
    return resolved


def sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def is_signature(name):
    return name.startswith('META-INF/') and name.upper().endswith(SIGNATURE_SUFFIXES)


def verify_release_npk(path):
    """Decode the known bootstrap for static inspection; execute no game code."""
    sys.path.insert(0, str(PROJECT / 'tools'))
    from inspect_scripts import decode
    import xdis.unmarshal
    payload = path.read_bytes()
    count = struct.unpack_from('<I', payload, 4)[0]
    table = struct.unpack_from('<I', payload, 20)[0]
    if count <= 3407 or table < 28 or table + count * 28 > len(payload):
        raise PackageError('NPK 索引边界无效。')
    row = struct.unpack_from('<7I', payload, table + 3407 * 28)
    if row[6] != 0 or row[2] != row[3] or row[1] + row[2] > table:
        raise PackageError('NPK 的 3407 模块格式或边界无效。')
    code = xdis.unmarshal.load_code(decode(payload[row[1]:row[1] + row[2]]),
                                    62211, code_objects={})
    pending = [code]
    while pending:
        value = pending.pop()
        if hasattr(value, 'co_consts'):
            pending.extend(value.co_consts)
        elif isinstance(value, (tuple, list)):
            pending.extend(value)
        elif isinstance(value, (str, bytes)):
            text = value.decode('utf8', 'replace') if isinstance(value, bytes) else value
            if any(marker in text for marker in PROBE_MARKERS):
                raise PackageError('NPK 中仍有临时 latency probe；请使用 --without-probe 重新生成。')
    return hashlib.sha256(payload).hexdigest()


def inventory(archive):
    entries = archive.infolist()
    names = [entry.filename for entry in entries]
    if len(names) != len(set(names)):
        raise PackageError('APK 包含重复 ZIP 条目，拒绝重组。')
    return {entry.filename: (entry.file_size, entry.CRC, entry.compress_type)
            for entry in entries if not is_signature(entry.filename) and entry.filename != NPK_ENTRY}


def run_tool(stage, command, build, private_arguments=False):
    """Do not print commands or retain private-key-related signing diagnostics."""
    started = time.perf_counter()
    process = subprocess.run([str(value) for value in command], stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, check=False)
    elapsed = time.perf_counter() - started
    if private_arguments:
        if process.returncode:
            raise PackageError('%s 失败，退出码 %d；未输出签名参数或密钥相关诊断。'
                               % (stage, process.returncode))
        return '', elapsed
    stdout = process.stdout.decode('utf8', 'replace')
    stderr = process.stderr.decode('utf8', 'replace')
    (build / (stage + '.log')).write_text(stdout + stderr, encoding='utf8')
    if process.returncode:
        raise PackageError('%s 失败，退出码 %d；见构建子目录内同名日志。'
                           % (stage, process.returncode))
    return stdout + stderr, elapsed


def signer_digest(output):
    values = re.findall(r'^Signer #\d+ certificate SHA-256 digest:\s*([0-9a-fA-F]{64})\s*$',
                        output, re.MULTILINE)
    if len(values) != 1:
        raise PackageError('需要恰好一个签名证书。')
    return values[0].lower()


def write_unsigned(npk, destination):
    """Copy every payload except old signatures; replace exactly one NPK."""
    with zipfile.ZipFile(BASE_APK) as source:
        expected = inventory(source)
        if sum(entry.filename == NPK_ENTRY for entry in source.infolist()) != 1:
            raise PackageError('R18 中必须恰好有一个 assets/script.npk。')
        manifest = source.read('AndroidManifest.xml')
        with zipfile.ZipFile(destination, 'w', allowZip64=True) as target:
            target.comment = source.comment
            for entry in source.infolist():
                if is_signature(entry.filename):
                    continue
                if entry.filename == NPK_ENTRY:
                    replacement = copy.copy(entry)
                    replacement.extra = b''  # zipalign will generate final alignment.
                    replacement.compress_type = zipfile.ZIP_STORED
                    replacement.file_size = npk.stat().st_size
                    with npk.open('rb') as original, target.open(replacement, 'w') as output:
                        shutil.copyfileobj(original, output, BUFFER)
                else:
                    retained = copy.copy(entry)
                    retained.extra = b''
                    with source.open(entry) as original, target.open(retained, 'w') as output:
                        shutil.copyfileobj(original, output, BUFFER)
    return expected, manifest


def verify_payloads(apk, expected, manifest, expected_npk_hash):
    with zipfile.ZipFile(apk) as final:
        if inventory(final) != expected:
            raise PackageError('非签名、非 NPK 的 ZIP 条目集合/大小/CRC/压缩方式发生变化。')
        if sum(entry.filename == NPK_ENTRY for entry in final.infolist()) != 1:
            raise PackageError('最终 APK 的 script.npk 条目不唯一。')
        if final.getinfo(NPK_ENTRY).compress_type != zipfile.ZIP_STORED:
            raise PackageError('最终 NPK 必须使用 ZIP_STORED。')
        if final.read('AndroidManifest.xml') != manifest:
            raise PackageError('AndroidManifest.xml 字节发生变化。')
        with final.open(NPK_ENTRY) as stream:
            final_npk_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
        if final_npk_hash != expected_npk_hash:
            raise PackageError('最终 NPK 的 SHA-256 与输入不一致。')
        failed = final.testzip()
        if failed is not None:
            raise PackageError('ZIP 完整性校验失败：%s' % failed)


def package(npk_argument, output_argument):
    if os.name != 'nt':
        raise PackageError('本工具使用现有 Windows SDK，且依赖 Windows 的无覆盖原子重命名。')
    output = output_path(output_argument)
    npk = Path(npk_argument).resolve(strict=True)
    if not npk.is_file() or npk.stat().st_size < 28:
        raise PackageError('--npk 必须指向有效的非空 NPK 文件。')
    for required in (BASE_APK, JAVA, SIGNER, ZIPALIGN, KEY, CERTIFICATE):
        if not required.is_file():
            raise PackageError('缺少必需文件，停止；不会生成替代签名身份：%s' % required)
    # Read only the public certificate. The private key is accessed solely by apksigner.
    certificate = x509.load_pem_x509_certificate(CERTIFICATE.read_bytes())
    certificate_digest = certificate.fingerprint(hashes.SHA256()).hex()
    if certificate_digest != EXPECTED_CERTIFICATE:
        raise PackageError('现有证书指纹与 R18 签名身份不一致。')
    build_root = workspace_path(HERE / 'release-build')
    build_root.mkdir(parents=True, exist_ok=True)
    build_root = workspace_path(build_root)
    build = Path(tempfile.mkdtemp(prefix=output.stem[:40] + '-', dir=str(build_root)))
    unsigned, aligned, signed = [build / name for name in ('unsigned.apk', 'aligned.apk', 'signed.apk')]
    timings = {}
    signer = [JAVA, '-Xmx2g', '-jar', SIGNER]
    print('构建目录：%s' % build, flush=True)
    print('校验 R18 的原签名。', flush=True)
    base_verification, timings['base_signature_verify_seconds'] = run_tool('base-signature-verify',
        signer + ['verify', '--verbose', '--print-certs', BASE_APK], build)
    if signer_digest(base_verification) != certificate_digest:
        raise PackageError('R18 APK 的签名证书与现有证书不一致。')
    started = time.perf_counter()
    npk_hash = verify_release_npk(npk)
    timings['npk_static_verify_seconds'] = time.perf_counter() - started
    print('复制 APK 条目并替换 assets/script.npk。', flush=True)
    started = time.perf_counter()
    expected, manifest = write_unsigned(npk, unsigned)
    timings['zip_copy_seconds'] = time.perf_counter() - started
    print('对齐并使用现有签名身份签名。', flush=True)
    _, timings['align_seconds'] = run_tool('align',
        [ZIPALIGN, '-f', '-P', '16', '4', unsigned, aligned], build)
    _, timings['sign_seconds'] = run_tool('sign', signer + [
        'sign', '--key', KEY, '--cert', CERTIFICATE,
        '--v1-signing-enabled', 'true', '--v2-signing-enabled', 'true',
        '--v3-signing-enabled', 'true', '--v4-signing-enabled', 'false',
        '--out', signed, aligned], build, private_arguments=True)
    print('验证签名、对齐、资源集合和 NPK。', flush=True)
    verification, timings['signature_verify_seconds'] = run_tool('signature-verify',
        signer + ['verify', '--verbose', '--print-certs', signed], build)
    if signer_digest(verification) != certificate_digest:
        raise PackageError('最终 APK 的签名证书不匹配 R18。')
    _, timings['alignment_verify_seconds'] = run_tool('alignment-verify',
        [ZIPALIGN, '-c', '-P', '16', '4', signed], build)
    started = time.perf_counter()
    verify_payloads(signed, expected, manifest, npk_hash)
    timings['payload_verify_seconds'] = time.perf_counter() - started
    final_hash = sha256(signed)
    final_bytes = signed.stat().st_size
    output.parent.mkdir(parents=True, exist_ok=True)
    if workspace_path(output) != output:
        raise PackageError('输出目录在构建中发生变化，拒绝发布。')
    output_path(output)  # Recheck after the long copy/sign/verify stages.
    # On Windows os.rename refuses an existing destination, including a racing
    # creator. The verified file moves atomically; no partial final APK appears.
    os.rename(str(signed), str(output))
    report = dict(output=str(output), bytes=final_bytes, sha256=final_hash,
        build_directory=str(build), base_apk=str(BASE_APK), npk=str(npk),
        npk_sha256=npk_hash, signer_certificate_sha256=certificate_digest,
        checks=dict(signature_verified=True, certificate_matches_r18=True,
            alignment_verified=True, payload_inventory_crc_size_compression_verified=True,
            manifest_bytes_preserved=True, single_npk_hash_verified=True,
            known_latency_probe_markers_absent=True, testzip_verified=True),
        timings=timings, device_install_test='not_run')
    report_path = build / 'release-report.json'
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    (build / 'final.apk.sha256').write_text('%s  %s\n' % (final_hash, output.name), encoding='utf8')
    print(json.dumps(dict(output=str(output), sha256=final_hash, report=str(report_path)),
                     ensure_ascii=False), flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--npk', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    try:
        package(args.npk, args.output)
    except Exception as error:
        print('打包停止：%s' % error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
