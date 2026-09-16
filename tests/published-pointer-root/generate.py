#!/usr/bin/env python3
"""Compile the real LLVM transform and package one shared-map KVM diagnostic."""
import json
from pathlib import Path
import shlex
import struct
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import elf_audit
import target_successor_image as image
out = Path(sys.argv[1]).resolve()
out.mkdir()
mode = sys.argv[2] if len(sys.argv)>2 else 'raw'
assert mode in {'raw','readonly','write','oob'}
source = ROOT / 'tools/component-gen/ebpfos_published_roots.cpp'
flags = shlex.split(subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags'], text=True))
subprocess.run(['clang++-18', str(source), *flags, '-l:libLLVM.so.18.1', '-O2', '-o', str(out/'analyzer')], check=True)
here = Path(__file__).resolve().parent
input_ir = here/'input.ll'
declarations = here/'declarations.json'
extra = []
if mode != 'raw':
    text = (here/'readonly.ll').read_text()
    if mode == 'write':
        text = text.replace(' %value = load volatile i32, ptr %field', ' store volatile i32 43, ptr %field\n %value = load volatile i32, ptr %field')
    if mode == 'oob':
        text = text.replace('getelementptr %struct.kmem_cache, ptr %cache, i64 0, i32 3', 'getelementptr %struct.kmem_cache, ptr %cache, i64 1, i32 0')
    input_ir = out/'input.ll'
    input_ir.write_text(text)
    records = json.loads(declarations.read_text())
    records[0].update(object_type='struct.kmem_cache', object_access='read-only')
    declarations = out/'declarations.json'
    declarations.write_text(json.dumps(records))
    btf = out/'btf.json'
    btf.write_bytes(subprocess.check_output([str(ROOT/'kernel/tools/bpf/bpftool/bpftool'), '-j', 'btf', 'dump', 'file', str(ROOT/'.build/kernel-x86_64-arena-storage/vmlinux'), 'format', 'raw']))
    extra = [str(btf)]
subprocess.run([str(out/'analyzer'), str(input_ir), str(declarations), str(out/'transformed.ll'), str(out/'certificates.json'), *extra], check=True)
image.compile_bpf_image((ROOT/'.build/llvm19/usr/bin/clang-19').resolve(), out/'transformed.ll', out/'operation.o', 512, bpf_cpu='v3')
parsed = elf_audit.parse_elf(out/'operation.o', allow_duplicate_section_names=True)
(out/'relocations.json').write_text(json.dumps(parsed['relocations'], indent=2))
(out/'symbols.json').write_text(json.dumps(parsed['symbols'], indent=2))
section = next(s for s in parsed['sections'] if s['name'] == '.text')
body = bytearray((out/'operation.o').read_bytes()[section['offset']:section['offset']+section['size']])
# Ordinary globals share one map: slot0, payload8, calls16, rejection24.
# Descriptor is deliberately at64, distinct from its canonical numeric identity.
ordinary = {'slot':0, 'payload':8, 'calls':16, '__ebpfos_published_identity_rejected':24, 'seen':32, 'observer':64}
if mode != 'raw': ordinary.update(observer=88, alias_seen=40)
canonical = 0xffff888002000040
certificate, = json.loads((out/'certificates.json').read_text())
roles = []
for relocation in parsed['relocations']:
    if relocation['target'] != '.text': continue
    offset = relocation['offset']
    if relocation['type']==10 and mode!='raw':
        assert relocation['symbol']==certificate['readonly_cast_symbol'] and body[offset]==0x85
        body[offset+1]=0x20
        struct.pack_into('<i',body,offset+4,certificate['kfunc_btf_id'])
        roles.append({'instruction':offset//8,'symbol':relocation['symbol'],'role':'readonly-kfunc'})
        continue
    assert relocation['type'] == 1, relocation
    assert body[offset] == 0x18 and body[offset+8] == 0
    symbol = relocation['symbol']
    addend = struct.unpack_from('<i', body, offset+4)[0]
    if symbol == certificate['canonical_identity_symbol']:
        assert addend == 0
        struct.pack_into('<I', body, offset+4, canonical & 0xffffffff)
        struct.pack_into('<I', body, offset+12, canonical >> 32)
        role = 'scalar-canonical-identity'
    else:
        if symbol == certificate['arena_root_symbol']:
            root_offset = 64 + addend
        elif symbol in ordinary:
            root_offset = ordinary[symbol] + addend
        else:
            raise AssertionError(relocation)
        body[offset+1] = (body[offset+1]&15) | 0x20
        struct.pack_into('<i',body,offset+4,1)
        struct.pack_into('<i',body,offset+12,root_offset)
        role = 'shared-map-object'
    roles.append({'instruction':offset//8, 'symbol':symbol, 'role':role})
assert any(r['role']=='scalar-canonical-identity' for r in roles)
(out/'roles.json').write_text(json.dumps(roles,indent=2))
entry = next(s['value']//8 for s in parsed['symbols'] if s['name']=='run' and s['type']==2)
# Select the source entry without rewriting any source function or call.
prefix = struct.pack('<BBhiBBhi', 0x85, 0x10, 0, entry+1, 0x95, 0, 0, 0)
(out/'operation.bin').write_bytes(prefix+body)
print('PUBLISHED_POINTER_ROOT_FIXTURE_PASS instructions='+str(len(body)//8+2))
