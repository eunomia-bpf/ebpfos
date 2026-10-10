#!/usr/bin/env python3
"""Post-run static inspection of saved ELF and public JIT disassembly; no execution."""
import argparse
import csv
import gzip
import re
from pathlib import Path
from run import wk

parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--csv-dir', type=Path, required=True)
args = parser.parse_args()
rows = []
for style in ['inline', 'shared']:
    for dispatch in ['tree', 'guard', 'hint']:
        name = dispatch + '_' + style
        bpf = gzip.decompress((args.out / (name + '-entry-disassembly.gz')).read_bytes()).decode()
        jit = gzip.decompress((args.out / (name + '-f0-jit-disassembly.gz')).read_bytes()).decode()
        bpf_ops = re.findall(r'^\s*[0-9]+:\s+(?:[0-9a-f]{2}\s+)+\s*(\S.*)$', bpf, re.M)
        jit_ops = []
        for line in jit.splitlines():
            m = re.match(r'^\s*[0-9a-f]+:\s+((?:[0-9a-f]{2}\s+)+)\s*([a-z][a-z0-9]*)\s*(.*)$', line)
            if m: jit_ops.append((bytes.fromhex(m[1]), m[2], m[3]))
        conditional = [(b,op,arg) for b,op,arg in jit_ops if op.startswith('j') and not op.startswith('jmp')]
        rows.append(dict(entry=name, elf_instructions=len(bpf_ops), elf_slots=len(bpf_ops)+sum(op.endswith(' ll') for op in bpf_ops),
            elf_conditional_branches=sum(op.startswith('if ') for op in bpf_ops),
            elf_direct_calls=sum(op.startswith('call ') for op in bpf_ops),
            elf_call_order=';'.join(re.findall(r'R_BPF_64_32\s+(\S+)', bpf)),
            jit_conditional_branches=len(conditional), jit_near_conditional_branches=sum(len(b)==6 for b,op,arg in conditional),
            jit_direct_calls=sum(op.startswith('call') and not arg.startswith('*') for b,op,arg in jit_ops),
            jit_pushes=sum(op.startswith('push') for b,op,arg in jit_ops),
            jit_pops=sum(op.startswith('pop') for b,op,arg in jit_ops),
            jit_leave=sum(op=='leave' for b,op,arg in jit_ops)))
with (args.csv_dir / 'shape.csv').open('w', newline='') as stream:
    writer=csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
def native_text(dump):
    instructions,relocations={},[]
    for line in dump.splitlines():
        m=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)',line)
        if m:
            start=int(m[1],16)
            for offset,byte in enumerate(bytes.fromhex(m[2])):
                assert start+offset not in instructions
                instructions[start+offset]=byte
        m=re.match(r'^\s*([0-9a-f]+):\s+(R_\S+)\s+(\S+)',line)
        if m: relocations.append((int(m[1],16),m[2],m[3]))
    assert sorted(instructions)==list(range(len(instructions)))
    return bytes(instructions[i] for i in range(len(instructions))),relocations
texts={}
for style in ['inline','shared']:
    for dispatch in ['tree','guard','hint']:
        name=dispatch+'_'+style
        rc,dump=wk.invoke(['llvm-objdump-18','-dr',args.out/'work'/(name+'.native.o')],args.out/(name+'-native-object-disassembly.gz'))
        assert rc==0
        texts[(style,dispatch)]=native_text(dump)
code=[]
for style in ['inline','shared']:
    for left,right in [('guard','tree'),('hint','guard'),('hint','tree')]:
        lb,lr=texts[(style,left)];rb,rr=texts[(style,right)]
        code.append(dict(style=style,comparison=left+'_minus_'+right,left_bytes=len(lb),right_bytes=len(rb),equal_text=int(lb==rb),left_relocations=len(lr),right_relocations=len(rr),equal_relocations=int(lr==rr)))
with (args.csv_dir/'native-code.csv').open('w',newline='') as stream:
    writer=csv.DictWriter(stream,fieldnames=list(code[0]),lineterminator='\n');writer.writeheader();writer.writerows(code)
print('native-code.csv',len(code),'rows',(args.csv_dir/'native-code.csv').stat().st_size,'bytes')
(args.out / 'inspect.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
print('shape.csv',len(rows),'rows',(args.csv_dir / 'shape.csv').stat().st_size,'bytes')
