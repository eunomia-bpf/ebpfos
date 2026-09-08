#!/usr/bin/env python3
"""Build an executable fixture through the production GS-store lowering."""
import hashlib
import json
from pathlib import Path
import struct
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/component-gen'))
import percpu_read_lowering

output = Path(sys.argv[1])
template = 'movq $1, %gs:$0'
descriptor = dict(abi='direct',signature='void(ptr,i64)',qualifiers='sideeffect',
    arguments=[dict(type='ptr',value_kind='dynamic'),dict(type='i64',value_kind='dynamic')],
    template=template,constraints='=*m,re,~{dirflag},~{fpsr},~{flags}',
    descriptor_identity='fixture-gs-store',
    template_sha256='sha256:' + hashlib.sha256(template.encode()).hexdigest())
instructions = [(0xb7,6,0,41),(0x18,0x21,0,1),(0,0,0,64),
                (0xbf,0x62,0,0),(0x85,0,0,5),(0x79,0x10,0,0),(0x95,0,0,0)]
program = bytearray(b''.join(struct.pack('<BBhi',*v) for v in instructions))
calls = [dict(instruction=4,provider_id='store',provider_kind='verified-koperation-leaf',
              descriptor_identities=['fixture-gs-store'])]
addresses = [dict(instruction=1,provider_id='object',provider_addend=0,arena_offset=64,
                  arena_slot=1,binding_kind='upstream-map-value-relocation')]
symbols = {'object':dict(id='object',bytes=8,section='.data..percpu',donor_resource=False)}
records = percpu_read_lowering.lower_stores(program,calls,addresses,symbols,
                                           {'store':descriptor},2,128,4096)
if len(records) != 1:
    raise SystemExit('production store lowering did not engage')
output.mkdir()
(output/'operation.bin').write_bytes(program)
(output/'lowering.json').write_text(json.dumps(records,indent=2)+'\n')
