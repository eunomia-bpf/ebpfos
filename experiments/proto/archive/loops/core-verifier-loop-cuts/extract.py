#!/usr/bin/env python3
"""Extract stock verdicts and block transport costs from retained raw."""
import argparse,csv,gzip,importlib.util,json,re,tarfile,sys
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file());HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
spec=importlib.util.spec_from_file_location('wk_transport',ROOT/'experiments/wk-whole-kernel/run.py')
wk=importlib.util.module_from_spec(spec);spec.loader.exec_module(wk)

def extract(out,dest):
    dest.mkdir(parents=True,exist_ok=True)
    def read(name):return gzip.decompress((out/name).read_bytes()).decode()
    def write(name,rows,fields=None):
        fields=fields or list(dict.fromkeys(k for r in rows for k in r));p=dest/name
        with p.open('w') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    files={}
    for archive in ['core-loop-cuts','core-loop-followup','core-loop-upperbound']:
        if not (out/('kvm/'+archive+'.tar.gz')).exists():continue
        with tarfile.open(out/('kvm/'+archive+'.tar.gz')) as a:
            files.update({m.name.removeprefix('./'):a.extractfile(m).read() for m in a if m.isfile()})
    rows=json.loads(read('rows-final.json.gz' if (out/'rows-final.json.gz').exists() else 'rows.json.gz'));admission=[];verdicts=[];bounds=[];cuts=[];code=[]
    def verdict(r,files,capacity):
        name=r['function'];variant=r['variant'];raw=files[str(r['id'])+'.verifier'].decode()
        row=dict(r);wk.apply_verdict(row,r,raw,files[str(r['id'])+'.libbpf'].decode())
        stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',raw)
        s=dict(zip(['processed','limit','max_states_per_insn','total_states','peak_states','mark_read'],map(int,stats[-1]))) if stats else {}
        admission.append(dict(function=name,variant=variant,body_slots=r['body_slots'],load_slots=r['load_instructions'],rc=r['rc'],errno=r['errno'],own_body_verdict=row['own_body_verdict'],failed_subprogram=row['failed_subprogram'],diagnostic=row['load_verifier_message'],log_capacity=capacity,log_bytes=len(raw.encode()),**{k:s.get(k) for k in ['processed','limit','max_states_per_insn','total_states','peak_states','mark_read']}))
        for v in row['subprogram_verdicts']:
            verdicts.append(dict(root=name,variant=variant,**{k:v.get(k) for k in ['function','subprogram','verdict','instruction','message']}))
    for r in rows:
        name=r['function'];variant=r['variant'];verdict(r,files,8*1024*1024)
        text=read(name+'-'+variant+'-lowered-boundaries.gz').split('\n',1)[1]
        for b in csv.DictReader(text.splitlines(),delimiter='\t'):
            bounds.append(dict(root=name,variant=variant,**b))
        if variant=='cuts':
            text=read(name+'-cuts.gz').split('\n',1)[1]
            cuts.extend(csv.DictReader(text.splitlines()))
        frames={n:int(size,16) for n,size in re.findall(r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-f]+)',read(name+'-'+variant+'-stack.gz'))}
        current=None;functions={}
        for line in read(name+'-'+variant+'-disassembly.gz').splitlines():
            if m:=re.match(r'^[0-9a-f]+ <([^>]+)>:',line):
                if not m[1].startswith('LBB'):
                    current=m[1];functions[current]=dict(root=name,variant=variant,function=current,slots=0,instructions=0,conditional_branches=0,direct_calls=0,frame_bytes=frames.get(current))
            if not current:continue
            if m:=re.match(r'^\s*\d+:\s+((?:[0-9a-f]{2} )+[0-9a-f]{2})\s+(.+)$',line):
                bytecode=bytes.fromhex(m[1]);f=functions[current];f['slots']+=len(bytecode)//8;f['instructions']+=1
                op=bytecode[0];f['direct_calls']+=op==0x85
                f['conditional_branches']+=(op & 7 in {5,6}) and (op & 0xf0 not in {0,0x80,0x90})
        code.extend(functions.values())
    if (out/'large-log-rows.json.gz').exists():
        with tarfile.open(out/'kvm/core-loop-large-logs.tar.gz') as a:
            large={m.name.removeprefix('./'):a.extractfile(m).read() for m in a if m.isfile()}
        measured=json.loads(read('large-log-rows.json.gz'))
        for index,m in measured.items():
            r=dict(rows[int(index)]);r.update(m);r['variant']+='-large-log';verdict(r,large,256*1024*1024)
    write('admission.csv',admission);write('subprograms.csv',verdicts,['root','variant','function','subprogram','verdict','instruction','message'])
    write('boundaries.csv',bounds);write('cuts.csv',cuts,['function','helper','block','instructions','inputs','input_bytes','output_bits'])
    write('code.csv',code)
    if (out/'wk-core-failures.json.gz').exists():
        original=json.loads(read('wk-core-failures.json.gz'))
        for r in original:
            origin=r.pop('verdict_cache_origin') or {}
            r.update(raw_run=origin.get('run'),raw_archive=origin.get('archive'),raw_load_id=origin.get('load_id'))
        write('wk-core-failures.csv',original);write('wk-counts.csv',json.loads(read('wk-counts.json.gz')))
    if (out/'canonical-core-boundaries.gz').exists():
        text=read('canonical-core-boundaries.gz').split('\n',1)[1]
        write('canonical-core-boundaries.csv',list(csv.DictReader(text.splitlines(),delimiter='\t')))
    print(json.dumps(admission,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--csv-dir',type=Path,default=HERE);a=p.parse_args();extract(a.out,a.csv_dir)
