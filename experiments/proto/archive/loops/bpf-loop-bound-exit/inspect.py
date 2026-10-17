#!/usr/bin/env python3
"""Recount saved JIT/native disassembly after the operand-free-line parser repair."""
import argparse
import csv
import gzip
import json
from pathlib import Path
from run import NAMES, ops

parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--csv-dir',type=Path,required=True)
args=parser.parse_args()
report=json.loads(gzip.decompress((args.out/'results.json.gz').read_bytes()))
jit,changes=[],[]
original={r['entry']:r for r in report['jit_entries']}
for name in NAMES:
    if name not in report['jit']:continue
    raw=gzip.decompress((args.out/(name+'-f0-jit-disassembly.gz')).read_bytes()).decode()
    instructions=ops(raw)
    row=dict(entry=name,bytes=report['jit'][name]['functions'][0]['bytes'],
        conditional_branches=sum(op.startswith('j') and not op.startswith('jmp') for op,arg in instructions),
        direct_calls=sum(op.startswith('call') and not arg.startswith('*') for op,arg in instructions),
        pushes=sum(op.startswith('push') for op,arg in instructions),
        pops=sum(op.startswith('pop') for op,arg in instructions),leaves=sum(op=='leave' for op,arg in instructions))
    jit.append(row)
    changes.append(dict(entry=name,original_pushes=original[name]['pushes'],corrected_pushes=row['pushes'],
        original_pops=original[name]['pops'],corrected_pops=row['pops'],
        original_conditional_branches=original[name]['conditional_branches'],corrected_conditional_branches=row['conditional_branches'],
        original_direct_calls=original[name]['direct_calls'],corrected_direct_calls=row['direct_calls']))
native=[]
for old in report['native_functions']:
    raw=gzip.decompress((args.out/('native-'+old['name']+'.gz')).read_bytes()).decode()
    instructions=ops(raw)
    native.append(dict(old,direct_calls=sum(op.startswith('call') and not arg.startswith('*') for op,arg in instructions),
        conditional_branches=sum(op.startswith('j') and not op.startswith('jmp') for op,arg in instructions)))
for name,values in [('jit-entries.csv',jit),('native-functions.csv',native),('inspection-correction.csv',changes)]:
    with (args.csv_dir/name).open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(values[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(values)
    print(name,len(values),'rows',(args.csv_dir/name).stat().st_size,'bytes')
(args.out/'inspection.json.gz').write_bytes(gzip.compress(json.dumps(dict(jit_entries=jit,native_functions=native,changes=changes),indent=2).encode()))
for name,path in [('inspect.py',Path(__file__)),('run-postrun.py',Path(__file__).with_name('run.py'))]:
    (args.out/(name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
print('No guest rerun; original results.json.gz and executed run.py.gz retained unchanged')
