#!/usr/bin/env python3
"""Extract repeated stock loads, scoped checks and actual loaded code."""
import argparse
import csv
import gzip
import json
import re
import tarfile
from pathlib import Path
SHAPES=['first4','last4','first16','last16']
QUANTA=[4,4,16,16]
STEPS=[64,64,16,16]

def extract(out,csv_dir):
    read=lambda stem:gzip.decompress((out/(stem+'.gz')).read_bytes()).decode()
    report=json.loads(read('results.json'));raw=read('checks.txt')
    loads=[];checks=[];maps=[]
    for line in raw.splitlines():
        if not line.startswith(('check ','load ','map ')):continue
        row=dict(p.split('=',1) for p in line.split()[1:])
        row={k:v if k=='entry' else int(v) for k,v in row.items()}
        (checks if line.startswith('check ') else maps if line.startswith('map ') else loads).append(row)
    key=lambda r:f'load{r["load"]}-{r["entry"]}'
    expected={f'load{l}-{s}' for l in range(4) for s in [*SHAPES,'empty']}
    assert len(loads)==20 and {key(r) for r in loads}==expected
    assert len(checks)==32 and {key(r) for r in checks}==expected-{f'load{l}-empty' for l in range(4)}
    assert len(maps)==20 and {key(r) for r in maps}==expected
    accepted={key(r) for r in loads if r['rc']==0}
    assert accepted==set(report['jit']) and len(accepted)==report['record']['admitted']==20
    assert {(key(r),r['cohort']) for r in checks}=={(k,c) for k in expected if not k.endswith('-empty') for c in [0,1]}
    for row in checks:
        assert row['counts']==row['native_matches']==row['bpf_matches']==256
        assert row['cohort'] in [0,1] and row['distribution']==row['pattern']==0
    assert sum(r['native_matches'] for r in checks)==report['record']['native_batches']==8192
    assert sum(r['bpf_matches'] for r in checks)==report['record']['correct_batches']==8192
    for row in loads:
        shape=row['entry'];i=SHAPES.index(shape) if shape in SHAPES else None;k=key(row)
        row['quantum']=QUANTA[i] if i is not None else 0;row['max_step_calls']=STEPS[i] if i is not None else 0;row['pointer_last']=int(shape.startswith('last'))
        row.update(report['verification'][k][-1] if report['verification'][k] else {})
        row['translated_slots']=report['jit'].get(k,{}).get('translated_slots','');row['jit_bytes']=report['jit'].get(k,{}).get('jit_bytes','')
    with tarfile.open(out/'kvm/bpf-private-continuation-work-count.tar.gz') as t:
        binaries={m.name.removeprefix('./'):t.extractfile(m).read() for m in t if m.isfile() and m.name.endswith('.bin')}
    funcs=[]
    for k,meta in report['jit'].items():
        load=int(k.split('-')[0][4:]);shape=k.split('-')[1];functions=meta['functions']
        assert len(functions)==(1 if shape=='empty' else 11)
        assert {f['name'] for f in functions}==({shape+'_entry'} if shape=='empty' else {shape+'_entry',shape+'_step',shape+'_record',*[f'inline_rec{i}' for i in range(8)]})
        for i,fn in enumerate(functions):
            end=functions[i+1]['bpf_offset'] if i+1<len(functions) else meta['translated_slots']
            code=binaries[f'0.load{load}.{shape}.f{i}.bin'];assert len(code)==fn['bytes']
            base=binaries[f'0.load0.{shape}.f{i}.bin']
            funcs.append(dict(load=load,entry=shape,name=fn['name'],translated_slots=end-fn['bpf_offset'],jit_bytes=fn['bytes'],jit_address=fn['address'],jit_bytes_equal_load0=int(code==base)))
    signatures=[];btf=list(csv.DictReader(read('btf-functions.csv').splitlines()));btf_names={r['name']:r for r in btf};assert len(btf)==21
    for shape in SHAPES:
        for role in ['step','record']:
            name=shape+'_'+role
            definition=re.search(r'^define [^\n]*@'+name+r'\(([^\n]*)\)[^\n]*$',read(shape+'-optimized-ir'),re.M)
            signatures.append(dict(name=name,physical_args=0 if not definition[1] else len(definition[1].split(',')),definition=definition[0],btf_args=btf_names[name]['arg_count'],btf_linkage=btf_names[name]['linkage']))
    stack=[dict(name=name,frame_bytes=int(size,16)) for name,size in re.findall(r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-f]+)',read('stack-sizes'))]
    trace=[];scope=[]
    for load in range(4):
        for shape in [*SHAPES,'empty']:
            k=f'load{load}-{shape}';log=read(k+'-verifier');lines=log.splitlines()
            if k not in accepted:
                for i,line in enumerate(lines,1):
                    if i>6 and i<=len(lines)-20:continue
                    trace.append(dict(load=load,entry=shape,line_number=i,text=line))
            scope.append(dict(load=load,entry=shape,admitted=int(k in accepted),log_bytes=len(log.encode()),log_lines=len(lines),memory_failures=';'.join(re.findall(r'[^\n]*(?:invalid mem access|invalid access to map value|unbounded memory access|invalid access to stack)[^\n]*',log)),work_limits=log.count('BPF program is too large. Processed 1000001 insn')))
    execution=[dict(kvm_runs=1,load_attempts=20,stock_admissions=len(accepted),copies=4,native_final_checks=report['record']['native_batches'],bpf_final_checks=report['record']['correct_batches'],count_min=0,count_max=255,timed_batches=report['record']['timing_samples'],guest=report['guest'][0])]
    symbols=[]
    for address,size,kind,name in re.findall(r'^(\d+)\s+(\d+)\s+(\w)\s+(\w+)$',read('native-symbols'),re.M):
        if name in btf_names:symbols.append(dict(name=name,native_bytes=int(size),native_address=int(address)))
    if csv_dir:
        tables=[('maps.csv',maps,None),('admission.csv',loads,None),('checks.csv',checks,None),('functions.csv',funcs,None),('signatures.csv',signatures,None),('stack.csv',stack,None),('failure-trace.csv',trace,['load','entry','line_number','text']),('log-scope.csv',scope,None),('execution.csv',execution,None),('btf-functions.csv',btf,None),('native-code.csv',symbols,None)]
        for filename,rows,fields in tables:
            with (csv_dir/filename).open('w',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=fields or list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
        total=sum(f.stat().st_size for f in csv_dir.glob('*.csv'));assert total<=1000000
        print(json.dumps(dict(csv_bytes=total,execution=execution)))
    else:print(json.dumps(dict(execution=execution,admission=loads)))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--csv-dir',type=Path,required=True);args=parser.parse_args();extract(args.out.resolve(),args.csv_dir)
