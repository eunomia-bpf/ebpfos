#!/usr/bin/env python3
"""Attach instruction origins; this is a static attribution, not a cycle model."""
import argparse
import csv
import re
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--instructions', type=Path, required=True)
p.add_argument('--ranges', type=Path, required=True)
a = p.parse_args()
rows = list(csv.DictReader(a.instructions.open()))
ranges = list(csv.DictReader(a.ranges.open()))
starts = {}
for row in rows:
    if row['arm'] == 'jit':
        starts.setdefault(row['function'], int(row['address'], 16))
for row in rows:
    if row['arm'] == 'native':
        row['origin'] = 'native source'
        continue
    function, op, args = row['function'], row['opcode'], row['operands']
    origin = 'source computation / register allocation'
    if function.startswith('__ebpfos_native_member_'):
        origin = 'extra native-forwarding frame (disabled removal: trusted-pointer proof missing)'
    elif function.startswith('__ebpfos_scalar_computation.'):
        origin = 'outlined scalar bit-index computation'
    elif op in ['endbr64', 'nop', 'nopl', 'nopw']:
        origin = 'stock JIT entry patch area / landing pad'
    elif op in ['push', 'pop', 'leave', 'ret'] or (op in ['mov', 'sub'] and ('%rsp' in args or '%rbp' in args)):
        origin = 'register saves / stock frame'
    elif re.search(r'-0x[0-9a-f]+\(%rbp\)', args):
        origin = 'BPF register-allocation spill'
    elif op.startswith('call'):
        origin = 'extra compiled call boundary' if row['target'].startswith('JIT:') else 'source native call'
        if row['target'] == 'bpf_per_cpu_ptr':
            origin = 'extra per-CPU address lookup / bounds check'
        if row['target'] in ['native_irq_disable', 'native_irq_enable']:
            origin = 'native primitive boundary (native source has inline IRQ instructions)'
    elif op == 'ud2':
        origin = 'explicit failed pointer check'
    elif op == 'mov' and re.search(r'\$0xffffffff81[0-9a-f]+', args):
        origin = 'absolute original-global address materialization'
    if function == 'cputime_adjust':
        offset = int(row['address'], 16)-starts[function]
        for span in ranges:
            if int(span['start_offset_hex'], 16) <= offset < int(span['end_offset_hex_exclusive'], 16):
                origin = span['origin']+'; '+span['implementation']
                break
    row['origin'] = origin
for i, row in enumerate(rows):
    if row['arm'] != 'jit' or row['opcode'] != 'mov' or '$0xffffffffff600000,%r10' not in row['operands']:
        continue
    for following in rows[i:i+13]:
        if following['function'] != row['function'] or following['arm'] != 'jit':
            break
        if following['opcode'] != 'ja':
            continue
        address = following['operands'].split()[0]
        target = next((x for x in rows[i:i+15] if x['address'] == address and x['function'] == row['function']), None)
        if target:
            for x in rows[i:i+15]:
                if x['function'] == row['function'] and int(row['address'], 16) <= int(x['address'], 16) < int(address, 16):
                    x['origin'] = 'extra probe-memory guard; stock BPF_PROBE_MEM JIT expansion'
            target['origin'] = 'source load protected by probe-memory guard'
        break
with a.instructions.open('w') as f:
    out = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
    out.writeheader()
    out.writerows(rows)
