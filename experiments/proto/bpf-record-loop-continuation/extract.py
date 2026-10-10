#!/usr/bin/env python3
"""Extract stock verdicts, all workload counts, code and physical signatures."""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path
SHAPES=['raw1','checked1','checked4','checked16','checked40'];QUANTA=[1,1,4,16,40]

def extract(out,csv_dir):
    read=lambda stem:gzip.decompress((out/(stem+'.gz')).read_bytes()).decode()
    report=json.loads(read('results.json'));raw=read('checks.txt')
    # stderr can split a buffered stdout record. Remove only complete libbpf warning
    # spans, keeping every stdout character and recording their raw byte positions.
    removed=[dict(offset=m.start(),text=m[0].rstrip('\n')) for m in re.finditer(r'libbpf:[^\n]*\n',raw)]
    clean=re.sub(r'libbpf:[^\n]*\n','',raw)
    (out/'checks-stdout.txt.gz').write_bytes(gzip.compress(clean.encode()))
    checks,negatives,loads=[],[],[]
    for line in clean.splitlines():
        if not line.startswith(('check ','negative ','load ')):continue
        row=dict(p.split('=',1) for p in line.split()[1:])
        row={k:v if k=='entry' else int(v) for k,v in row.items()}
        (checks if line.startswith('check ') else negatives if line.startswith('negative ') else loads).append(row)
    assert len(loads)==5 and {r['entry'] for r in loads}==set(SHAPES)
    assert len(checks)==80 and len({tuple(r[k] for k in ['entry','cohort','distribution','pattern']) for r in checks})==80
    accepted={r['entry'] for r in loads if r['rc']==0}
    assert accepted==set(report['jit']) and len(accepted)==report['record']['admitted']
    for row in checks:
        shape=row['entry'];q=QUANTA[SHAPES.index(shape)]
        boundaries=sum(max(1,(n+q-1)//q)+1 for n in range(256))
        assert row['counts']==row['native_matches']==256 and row['native_boundaries']==boundaries
        assert row['bpf_matches']==(256 if shape in accepted else 0)
        assert row['bpf_boundaries']==(boundaries if shape in accepted else 0)
    assert sum(r['native_matches'] for r in checks)==report['record']['native_batches']==20480
    assert sum(r['bpf_matches'] for r in checks)==report['record']['correct_batches']==4096*len(accepted)
    assert sum(r['native_boundaries'] for r in checks)==report['record']['native_boundaries']
    assert sum(r['bpf_boundaries'] for r in checks)==report['record']['bpf_boundaries']
    assert len(negatives)==report['record']['negatives']==5*len(accepted-set(['raw1'])) and all(r['unchanged']==1 for r in negatives)
    for row in loads:
        shape=row['entry'];row['quantum']=QUANTA[SHAPES.index(shape)];row['checked_state']=int(shape!='raw1')
        row.update(report['verification'][shape][-1] if report['verification'][shape] else {})
        row['translated_slots']=report['jit'].get(shape,{}).get('translated_slots','');row['jit_bytes']=report['jit'].get(shape,{}).get('jit_bytes','')
    funcs=[]
    for shape,meta in report['jit'].items():
        functions=meta['functions'];assert len(functions)==11
        assert {f['name'] for f in functions}=={shape+'_entry',shape+'_step',shape+'_record',*[f'inline_rec{i}' for i in range(8)]}
        for i,fn in enumerate(functions):
            end=functions[i+1]['bpf_offset'] if i+1<len(functions) else meta['translated_slots']
            funcs.append(dict(entry=shape,name=fn['name'],translated_slots=end-fn['bpf_offset'],jit_bytes=fn['bytes']))
    signatures=[]
    btf=list(csv.DictReader(read('btf-functions.csv').splitlines()));btf_names={r['name']:r for r in btf}
    for shape in SHAPES:
        for role in ['step','record']:
            name=shape+'_'+role
            definition=re.search(r'^define [^\n]*@'+name+r'\(([^\n]*)\)[^\n]*$',read(shape+'-optimized-ir'),re.M)
            signatures.append(dict(name=name,physical_args=0 if not definition[1] else len(definition[1].split(',')),definition=definition[0],btf_args=btf_names[name]['arg_count'],btf_linkage=btf_names[name]['linkage']))
    code=[]
    for name,size in re.findall(r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-f]+)',read('stack-sizes')):
        code.append(dict(name=name,frame_bytes=int(size,16)))
    trace=[];scope=[]
    for shape in SHAPES:
        log=read(shape+'-verifier');lines=log.splitlines()
        if shape not in accepted:
            for i,line in enumerate(lines,1):
                if i>6 and i<=len(lines)-20:continue
                trace.append(dict(entry=shape,line_number=i,text=line))
        scope.append(dict(entry=shape,admitted=int(shape in accepted),log_bytes=len(log.encode()),log_lines=len(lines),
            invalid_memory=';'.join(re.findall(r'[^\n]*(?:invalid mem access|invalid access to map value|unbounded memory access)[^\n]*',log)),
            work_limits=log.count('BPF program is too large. Processed 1000001 insn')))
    execution=[dict(kvm_runs=1,load_attempts=5,stock_admissions=len(accepted),native_final_checks=report['record']['native_batches'],bpf_final_checks=report['record']['correct_batches'],native_boundaries=report['record']['native_boundaries'],bpf_boundaries=report['record']['bpf_boundaries'],invalid_state_checks=len(negatives),valid_count_min=0,valid_count_max=255,timed_batches=0,guest=report['guest'][0])]
    host=[]
    for label,stem in [('initial','first-btf-reader-output'),('void-check-only','second-btf-reader-output'),('corrected','btf-reader-output')]:
        if not (out/(stem+'.gz')).exists():continue
        output=read(stem);header=json.loads(output.splitlines()[0])
        host.append(dict(attempt=label,raw=stem+'.gz',rc=header['rc'],completed_function_rows=sum(line.startswith(tuple(['inline_rec','raw1_','checked'])) for line in output.splitlines()[1:])))
    assert host[-1]['rc']==0
    assert all(r['rc']==5 for r in host[:-1])
    assert host[-1]['completed_function_rows']==23
    if csv_dir:
        for filename,rows,fields in [('admission.csv',loads,None),('checks.csv',checks,None),('negatives.csv',negatives,['entry','case','cursor','end','unchanged']),('functions.csv',funcs,['entry','name','translated_slots','jit_bytes']),('signatures.csv',signatures,None),('stack.csv',code,None),('failure-trace.csv',trace,['entry','line_number','text']),('log-scope.csv',scope,None),('execution.csv',execution,None),('btf-functions.csv',btf,None),('host-reader.csv',host,None),('stderr-spans.csv',removed,['offset','text'])]:
            with (csv_dir/filename).open('w',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=fields or list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
        total=sum(f.stat().st_size for f in csv_dir.glob('*.csv'));assert total<=1000000
        print(json.dumps(dict(csv_bytes=total,execution=execution,admission=loads)))
    else:print(json.dumps(dict(execution=execution,admission=loads)))
    return execution

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--csv-dir',type=Path,required=True);args=parser.parse_args();extract(args.out.resolve(),args.csv_dir)
