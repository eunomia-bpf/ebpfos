#!/usr/bin/env python3
"""Compile production LLVM pointer-storage lowering for the existing KVM runner."""
import json
from pathlib import Path
import struct
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools/component-gen'))
import elf_audit
import percpu_pointer_roots as roots
import target_successor_image as image

output = Path(sys.argv[1]).resolve()
output.mkdir()
providers = [json.loads(l) for l in (ROOT/'.build/selfhost-successor-component-graph/providers.ndjson').read_text().splitlines()]
read = next(p for p in providers if p.get('semantic_descriptor',{}).get('template') in ('movq %gs:${1:a}, $0','movq %gs:$1, $0')
            and p['semantic_descriptor']['qualifiers'] == 'sideeffect'
            and p['semantic_descriptor']['arguments'][0]['llvm_prefix'] == 'ptr elementtype(ptr)')
write = next(p for p in providers if p.get('semantic_descriptor',{}).get('template') == 'movq $1, %gs:$0'
             and p['semantic_descriptor']['qualifiers'] == 'sideeffect'
             and p['semantic_descriptor']['arguments'][0]['llvm_prefix'] == 'ptr elementtype(ptr)'
             and p['semantic_descriptor']['arguments'][1]['value_kind'] == 'dynamic')
# Fixture aliases reuse authenticated operation descriptors, not a hand-emitted memory operation.
read, write = dict(read,symbol='read_cpu'), dict(write,symbol='write_cpu')
source = output/'input.ll'
fixture = Path(sys.argv[2]) if len(sys.argv) >= 3 else Path(__file__).with_name('operation.ll')
source.write_text(roots.annotate_accesses(fixture.read_text(),[read,write]))
flags = subprocess.check_output(['llvm-config','--cxxflags','--ldflags'],text=True).split()
subprocess.run(['clang++','-std=c++17','-I'+str(ROOT/'tools/component-gen'),
    str(Path(__file__).with_name('transform.cpp')),*flags,'-l:libLLVM.so.18.1','-o',str(output/'transform')],check=True)
result = subprocess.run([str(output/'transform'),str(source),str(output/'transformed.ll')]+([sys.argv[3] if len(sys.argv)==4 else 'copy'] if len(sys.argv)>=3 else []),capture_output=True,text=True,check=True)
record = json.loads(result.stdout)['percpu_pointer_roots']
if len(record) != 1: raise SystemExit('expected one source storage root')
(output/'storage.json').write_text(json.dumps(record,indent=2)+'\n')
image.compile_bpf_image((ROOT/'.build/llvm19/usr/bin/clang-19').resolve(),output/'transformed.ll',output/'operation.o',512)
parsed = elf_audit.parse_elf(output/'operation.o',allow_duplicate_section_names=True)
section = next(s for s in parsed['sections'] if s['name']=='.text')
body = bytearray((output/'operation.o').read_bytes()[section['offset']:section['offset']+section['size']])
source_symbol = dict(name='slot',symbol_type=1,section='.data..percpu',bytes=8,donor_resource=False)
offset = roots.storage_offset(record[0],[source_symbol],lambda s,a:64,128,4096)
relocations = [r for r in parsed['relocations'] if r['target']=='.text']
if not relocations: raise SystemExit('missing compiled storage relocation')
for r in relocations:
    if r['symbol'] != record[0]['arena_root_symbol'] or r['type'] != 1:
        raise SystemExit('unexpected fixture relocation')
    place=r['offset']
    if body[place]!=0x18 or body[place+1] & 0xf0 or body[place+8:place+16]!=bytes(8):
        raise SystemExit('noncanonical root LDDW')
    body[place+1] |= 0x20
    struct.pack_into('<i',body,place+4,1)
    struct.pack_into('<i',body,place+12,offset)
# Supply two different, live pointers into the same owned map to the compiled function.
args = [(0x18,0x21,0,1),(0,0,0,256),(0x18,0x22,0,1),(0,0,0,272)]
(output/'operation.bin').write_bytes(b''.join(struct.pack('<BBhi',*i) for i in args)+body)
print('LLVM_POINTER_STORAGE_FIXTURE_PASS source_pointer_stores=2 source_pointer_loads=2 cpu_slot=192')
