"""Reconstruct and check R40 bootstrap source strings without executing them."""
import ast
import hashlib
import json
from pathlib import Path
import re

CLIENT = Path(__file__).resolve().parents[1] / 'client'
PARTS = CLIENT / 'bootstrap'
REFERENCE = re.compile(r"__frxy_source__\('([a-z0-9_]+\.py)'\)")


def render(path, names):
    def source(match):
        name = match.group(1)
        names.add(name)
        return repr((CLIENT / name).read_bytes())
    return REFERENCE.sub(source, path.read_bytes().decode('utf8'))


if __name__ == '__main__':
    expected = json.loads((PARTS / 'sha256.json').read_text('utf8'))
    names = set()
    for index, digest in expected.items():
        path = PARTS / ('part_%02d.py' % int(index))
        source = render(path, names)
        ast.parse(source)
        if hashlib.sha256(source.encode('utf8')).hexdigest() != digest:
            raise SystemExit('Source mismatch in ' + path.name)
    print('R40 verified: %d bootstrap parts and %d source files' % (len(expected), len(names)))
