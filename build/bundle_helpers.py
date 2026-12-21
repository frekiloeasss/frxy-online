"""R40 bundle assembly requires the local NeoX packaging toolchain."""
import hashlib
import json
import struct
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from build_single_apk import decode, encode
import xdis.unmarshal

REVISION='20261103-r40-battle-sync'

def replace_const(compiled,before,after):
    wire=b's'+struct.pack('<I',len(before))+before
    assert compiled.count(wire)==1
    return compiled.replace(wire,b's'+struct.pack('<I',len(after))+after,1)

def sources_replace(compiled,old,new):
    matches=0
    for constant in xdis.unmarshal.load_code(compiled,62211,code_objects={}).co_consts:
        if isinstance(constant,str) and repr(old) in constant:
            updated=constant.replace(repr(old),repr(new))
            compiled=replace_const(compiled,constant.encode('ascii'),updated.encode('ascii'))
            matches+=1
    assert matches>0
    return compiled

def emit(raw,compiled,destination,**metadata):
    table=struct.unpack_from('<I',raw,20)[0]
    count=struct.unpack_from('<I',raw,4)[0]
    rows=[struct.unpack_from('<7I',raw,table+i*28) for i in range(count)]
    row=list(rows[3407])
    payload=encode(compiled)
    out=bytearray(raw[:table]+payload+raw[table:])
    newtable=table+len(payload)
    struct.pack_into('<I',out,20,newtable)
    row[1:4]=[table,len(payload),len(payload)]
    struct.pack_into('<7I',out,newtable+3407*28,*row)
    checks=dict(roundtrip=decode(out[table:table+len(payload)])==compiled,
        original_payload_preserved=raw[24:table]==out[24:table],
        other_entries_preserved=all(rows[i]==struct.unpack_from('<7I',out,newtable+i*28) for i in range(count) if i!=3407))
    assert all(checks.values())
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_bytes(out)
    manifest=dict(sha256=hashlib.sha256(out).hexdigest(),bytes=len(out),observer=False,performance_probe_added=False,
        checks=checks,revision=REVISION,version_code=38,p2p_enabled=False,**metadata)
    destination.with_suffix('.manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    return manifest

