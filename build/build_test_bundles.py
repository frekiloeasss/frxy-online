"""Build local-only client and worker scripts from the reviewed R39 assets."""
import ast
import hashlib
import importlib.util
import struct
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASES = (
    ('client', 'artifacts/bases/script.r39-final.npk',
     'e614e50df95e9093c5d7d426657987752e7a25f878ed77e772021b6b877c746b'),
    ('worker', 'artifacts/bases/script.native-worker.npk',
     '5ba014e1f0c08de30decde37f9949486a702001f41948ed508cb8aa4a97d5491'),
)


def main():
    spec = importlib.util.spec_from_file_location('r40_builder', ROOT / 'build/bundle_helpers.py')
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    builder.REVISION = '20261103-r39-battle-test'
    source = (ROOT / 'client/client_world_sync.py').read_bytes()
    for kind, path, digest in BASES:
        raw = (ROOT / path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError('Unverified baseline: ' + path)
        table = struct.unpack_from('<I', raw, 20)[0]
        _, start, size, *_ = struct.unpack_from('<7I', raw, table + 3407 * 28)
        compiled = builder.decode(raw[start:start + size])
        code = builder.xdis.unmarshal.load_code(compiled, 62211, code_objects={})
        lines = [line for constant in code.co_consts if isinstance(constant, str)
                 for line in constant.splitlines() if line.startswith('exec(compile(')
                 and "'client_world_sync.py', 'exec'" in line]
        if len(lines) != 1:
            raise ValueError('Missing unique embedded world adapter')
        old = ast.literal_eval(ast.parse(lines[0]).body[0].value.args[0].args[0])
        if kind == 'worker':
            # Preserve the worker's own adapter and its validated stop logic.
            anchor = b"            properties = {}\n            for key in PROPERTIES:\n"
            maximum_hp = (b"            if type(entity).__name__ == 'Monster' and entity.mhp > 0:\n"
                          b"                data['mhp'] = entity.mhp\n")
            if old.count(anchor) != 1 or maximum_hp not in source.replace(b'\r\n', b'\n'):
                raise ValueError('Unexpected monster snapshot producer')
            source_to_embed = old.replace(anchor, maximum_hp + anchor, 1)
        else:
            source_to_embed = source
        ast.parse(source_to_embed)
        compiled = builder.sources_replace(compiled, old, source_to_embed)
        report = builder.emit(raw, compiled, HERE / f'script.battle-{kind}.npk',
                                     test_only=True, private_worker=kind == 'worker')
        print(kind, report['sha256'])


if __name__ == '__main__':
    main()
