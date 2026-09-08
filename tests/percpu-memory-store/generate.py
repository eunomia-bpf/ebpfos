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
if '--atomic' in sys.argv[2:]:
    program, calls, addresses, symbols, semantics = bytearray(), [], [], {}, {}
    for index, (width, amount) in enumerate(((4,1),(4,-1),(8,1),(8,-1)) * 2):
        offset = 64 + index * 16
        initial = 40 if amount == 1 else 42
        high = 0x55555555 if width == 4 else 0
        if index >= 4:
            initial = -1 if amount == 1 else 0
            high = 0x55555555 if width == 4 else initial
        root = len(program) // 8 + 2
        instructions = [(0x18,6,0,initial),(0,0,0,high),(0x18,0x21,0,1),
                        (0,0,0,offset),(0xbf,0x62,0,0),(0x85,0,0,5),
                        (0x18,0x21,0,1),(0,0,0,offset),
                        (0x18,0x22,0,1),(0,0,0,offset),(0x85,0,0,5)]
        program.extend(b''.join(struct.pack('<BBhi',*v) for v in instructions))
        identity = f'object{index}'
        symbols[identity] = dict(id=identity,bytes=8,section='.data..percpu',donor_resource=False)
        for position in (root,root+4,root+6):
            addresses.append(dict(instruction=position,provider_id=identity,provider_addend=0,
                arena_offset=offset,arena_slot=1,binding_kind='upstream-map-value-relocation'))
        calls.append(dict(instruction=root+3,provider_id='store',provider_kind='verified-koperation-leaf',
                          descriptor_identities=['fixture-gs-store']))
        template = ('inc' if amount == 1 else 'dec') + ('l' if width == 4 else 'q') + ' %gs:$0'
        semantic = dict(descriptor,template=template,signature='void(ptr,ptr)',
            constraints='=*m,*m,~{dirflag},~{fpsr},~{flags}',descriptor_identity=f'rmw{index}',
            arguments=[dict(type='ptr',value_kind='dynamic') for _ in range(2)],
            template_sha256='sha256:' + hashlib.sha256(template.encode()).hexdigest())
        semantics[f'rmw{index}'] = semantic
        calls.append(dict(instruction=root+8,provider_id=f'rmw{index}',
            provider_kind='verified-koperation-leaf',descriptor_identities=[f'rmw{index}']))
    program.extend(struct.pack('<BBhi',0x61,0x10,0,0)+struct.pack('<BBhi',0x95,0,0,0))
    semantics['store'] = descriptor
    stores = percpu_read_lowering.lower_stores(program,calls,addresses,symbols,semantics,2,128,4096)
    updates = percpu_read_lowering.lower_increments(program,calls,addresses,symbols,semantics,2,128,4096)
    if len(stores) != 8 or len(updates) != 8:
        raise SystemExit('production read-modify-write lowering did not engage')
    records = dict(stores=stores,updates=updates)
output.mkdir()
(output/'operation.bin').write_bytes(program)
(output/'lowering.json').write_text(json.dumps(records,indent=2)+'\n')
