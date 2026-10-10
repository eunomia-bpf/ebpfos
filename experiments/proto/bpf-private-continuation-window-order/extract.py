#!/usr/bin/env python3
"""Extract the scoped KVM checks, stock load counters and code interfaces."""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path
SHAPES=['first1', 'last1', 'first4', 'last4', 'first16', 'last16']
QUANTA=[1, 1, 4, 4, 16, 16]
STEPS=[255, 255, 64, 64, 16, 16]

def extract(out,csv_dir):
    read=lambda stem:gzip.decompress((out/(stem+'.gz')).read_bytes()).decode()
    report=json.loads(read('results.json'));raw=read('checks.txt')
    loads=[];checks=[]
    for line in raw.splitlines():
        if not line.startswith(('check ','load ')):continue
        row=dict(p.split('=',1) for p in line.split()[1:])
        row={k:v if k=='entry' else int(v) for k,v in row.items()}
        (checks if line.startswith('check ') else loads).append(row)
    assert len(loads)==7 and {r['entry'] for r in loads}==set([*SHAPES,'empty'])
    assert len(checks)==96 and len({tuple(r[k] for k in ['entry','cohort','distribution','pattern']) for r in checks})==96
    accepted={r['entry'] for r in loads if r['rc']==0}
    assert accepted==set(report['jit']) and len(accepted)==report['record']['admitted']
    for row in checks:
        assert row['counts']==row['native_matches']==256
        assert row['bpf_matches']==(256 if row['entry'] in accepted else 0)
    assert sum(r['native_matches'] for r in checks)==report['record']['native_batches']==24576
    assert sum(r['bpf_matches'] for r in checks)==report['record']['correct_batches']==4096*len(SHAPES)
    for row in loads:
        shape=row['entry'];i=SHAPES.index(shape) if shape in SHAPES else None;row['quantum']=QUANTA[i] if i is not None else 0;row['max_step_calls']=STEPS[i] if i is not None else 0;row['pointer_last']=int(shape.startswith('last'))
        row.update(report['verification'][shape][-1] if report['verification'][shape] else {})
        row['translated_slots']=report['jit'].get(shape,{}).get('translated_slots','');row['jit_bytes']=report['jit'].get(shape,{}).get('jit_bytes','')
    funcs=[]
    for shape,meta in report['jit'].items():
        functions=meta['functions'];assert len(functions)==(1 if shape=='empty' else 11)
        assert {f['name'] for f in functions}==({shape+'_entry'} if shape=='empty' else {shape+'_entry',shape+'_step',shape+'_record',*[f'inline_rec{i}' for i in range(8)]})
        for i,fn in enumerate(functions):
            end=functions[i+1]['bpf_offset'] if i+1<len(functions) else meta['translated_slots']
            funcs.append(dict(entry=shape,name=fn['name'],translated_slots=end-fn['bpf_offset'],jit_bytes=fn['bytes']))
    signatures=[];btf=list(csv.DictReader(read('btf-functions.csv').splitlines()));btf_names={r['name']:r for r in btf}
    assert len(btf)==27
    for shape in SHAPES:
        for role in ['step','record']:
            name=shape+'_'+role
            definition=re.search(r'^define [^\n]*@'+name+r'\(([^\n]*)\)[^\n]*$',read(shape+'-optimized-ir'),re.M)
            signatures.append(dict(name=name,physical_args=0 if not definition[1] else len(definition[1].split(',')),definition=definition[0],btf_args=btf_names[name]['arg_count'],btf_linkage=btf_names[name]['linkage']))
    stack=[dict(name=name,frame_bytes=int(size,16)) for name,size in re.findall(r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-f]+)',read('stack-sizes'))]
    trace=[];scope=[]
    for shape in [*SHAPES,'empty']:
        log=read(shape+'-verifier');lines=log.splitlines()
        if shape not in accepted:
            for i,line in enumerate(lines,1):
                if i>6 and i<=len(lines)-20:continue
                trace.append(dict(entry=shape,line_number=i,text=line))
        scope.append(dict(entry=shape,admitted=int(shape in accepted),log_bytes=len(log.encode()),log_lines=len(lines),
            memory_failures=';'.join(re.findall(r'[^\n]*(?:invalid mem access|invalid access to map value|unbounded memory access|invalid access to stack)[^\n]*',log)),
            work_limits=log.count('BPF program is too large. Processed 1000001 insn')))
    execution=[dict(kvm_runs=1,load_attempts=7,stock_admissions=len(accepted),native_final_checks=report['record']['native_batches'],bpf_final_checks=report['record']['correct_batches'],count_min=0,count_max=255,timed_batches=report['record']['timing_samples'],guest=report['guest'][0])]
    symbols=[]
    for address,size,kind,name in re.findall(r'^(\d+)\s+(\d+)\s+(\w)\s+(\w+)$',read('native-symbols'),re.M):
        if name in btf_names:symbols.append(dict(name=name,native_bytes=int(size)))
    if csv_dir:
        tables=[('admission.csv',loads,None),('checks.csv',checks,None),('functions.csv',funcs,['entry','name','translated_slots','jit_bytes']),('signatures.csv',signatures,None),('stack.csv',stack,None),('failure-trace.csv',trace,['entry','line_number','text']),('log-scope.csv',scope,None),('execution.csv',execution,None),('btf-functions.csv',btf,None),('native-code.csv',symbols,None)]
        for filename,rows,fields in tables:
            with (csv_dir/filename).open('w',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=fields or list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
        total=sum(f.stat().st_size for f in csv_dir.glob('*.csv'));assert total<=1000000
        print(json.dumps(dict(csv_bytes=total,execution=execution,admission=loads)))
    else:print(json.dumps(dict(execution=execution,admission=loads)))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--csv-dir',type=Path,required=True);args=parser.parse_args();extract(args.out.resolve(),args.csv_dir)
