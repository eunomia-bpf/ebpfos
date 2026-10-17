#!/usr/bin/env python3
"""Extract timings, real loaded instructions and their distinct scopes."""
import argparse,collections,csv,gzip,io,json,os,re,shlex,statistics,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
p=argparse.ArgumentParser();p.add_argument('--initial',type=Path,required=True);p.add_argument('--comparison',type=Path,required=True);a=p.parse_args()
def read(p):return json.load(gzip.open(p,'rt'))
def table(name,rows):
 rows=list(rows);assert rows;fields=list(dict.fromkeys(k for r in rows for k in r))
 with (HERE/(name+'.csv')).open('w') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/(name+'.csv')).stat().st_size<=1_000_000
samples=[];loads=[];checks=[];summary=[];code=[];native=[];controls=[];authorities=[]
for label,raw in [('initial',a.initial.resolve()),('comparison',a.comparison.resolve())]:
 cost=raw/'kvm/cost';assert gzip.decompress((cost/'control.rc.gz').read_bytes()).strip()==b'0'
 arms=['proof','checked'] if label=='initial' else ['proof','checked','guard']
 for name in ['clock-before','clock-after']:assert gzip.decompress((cost/(name+'.gz')).read_bytes()).strip()==b'tsc'
 rs=list(csv.DictReader(gzip.open(cost/'samples.csv.gz','rt')));assert len(rs)==3*4*63*len(arms)
 pairs=collections.defaultdict(dict)
 for r in rs:
  key=(int(r['copy']),int(r['index']),int(r['trial']));assert r['arm'] not in pairs[key]
  pairs[key][r['arm']]=int(r['total_ns'])/int(r['count']);samples.append(dict(run=label,**r))
 assert len(pairs)==756 and all(set(v)==set(arms) for v in pairs.values())
 for index in [0,1,4,9]:
  ps={k:v for k,v in pairs.items() if k[1]==index}
  for arm,base in [('checked','proof')]+([('guard','proof'),('guard','checked')] if label=='comparison' else []):
   delta=[v[arm]-v[base] for v in ps.values()];before=[v[base] for v in ps.values()];after=[v[arm] for v in ps.values()]
   copies=[statistics.median(v[arm]-v[base] for k,v in ps.items() if k[0]==n) for n in range(3)]
   summary.append(dict(run=label,index=index,form=arm,reference=base,pairs=len(delta),reference_median_ns=statistics.median(before),median_ns=statistics.median(after),paired_added_median_ns=statistics.median(delta),paired_added_p95_ns=sorted(delta)[int(.95*(len(delta)-1))],copy_added_min_ns=min(copies),copy_added_max_ns=max(copies),scope='128-call window averages; not single-call tails'))
 for r in csv.DictReader(gzip.open(cost/'loads.csv.gz','rt')):
  assert int(r['functions'])==2 and int(r['verified'])>0;loads.append(dict(run=label,**r))
 for r in csv.DictReader(gzip.open(cost/'checks.csv.gz','rt')):
  if r['control']=='invalid_entry':
   log=gzip.decompress((cost/('negative'+r['copy']+'.verifier.gz')).read_bytes()).decode()
   assert 'scalar exceeds declared global maximum 9' in log
  else:assert r['result']=='-34'
  checks.append(dict(run=label,**r))
 fields=list(csv.DictReader(gzip.open(raw/'fields.tsv.gz','rt'),delimiter='\t'))
 assert len(fields)==10*len(arms)
 for r in fields:assert r['btf_id']=='31811' and r['size']=='8';authorities.append(dict(run=label,**r))
 identity=read(raw/'identity.json.gz');frozen=raw/'work/sources'/identity['frozen']['git'];work=raw/'work/code';work.mkdir(exist_ok=True)
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader'],text=True))
 built=subprocess.run(['clang++-18',*flags,'-O2','-std=c++17','-I'+str(frozen),str(HERE/'audit.cpp'),'-o',str(work/'audit')],capture_output=True)
 (raw/'audit-build.gz').write_bytes(gzip.compress(json.dumps(dict(rc=built.returncode)).encode()+b'\n'+built.stdout+built.stderr));built.check_returncode()
 audit=subprocess.run([work/'audit',raw/'work/cost.bc',raw/'work/source.bc'],capture_output=True)
 (raw/'audit.gz').write_bytes(gzip.compress(json.dumps(dict(rc=audit.returncode)).encode()+b'\n'+audit.stdout+audit.stderr));audit.check_returncode()
 controls.extend(dict(run=label,**r) for r in json.loads(audit.stdout))
 for name in ['before_zero','after_zero']+(['guard_zero'] if label=='comparison' else []):
  functions=list(csv.DictReader(gzip.open(cost/(name+'.csv.gz'),'rt')));bpf=gzip.decompress((cost/(name+'.bpf.gz')).read_bytes());jit=gzip.decompress((cost/(name+'.jit.gz')).read_bytes())
  for n,f in enumerate(functions):
   start=int(f['bpf_offset']);end=int(functions[n+1]['bpf_offset']) if n+1<len(functions) else len(bpf)//8
   bytecode=[struct.unpack_from('<BBhi',bpf,k*8) for k in range(start,end)]
   body=jit[int(f['jit_offset']):int(f['jit_offset'])+int(f['jit_bytes'])]
   path=work/(name+'-'+str(n)+'.bin');path.write_bytes(body)
   result=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','--insn-width=16',path],text=True)
   (raw/(name+'-'+str(n)+'-disassembly.gz')).write_bytes(gzip.compress(result.encode()))
   instructions=[]
   for line in result.splitlines():
    match=re.match(r'\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}\s+)+)\s*(\S.*)$',line)
    if match:
     offset,encoded,asm=match.groups();instructions.append(dict(run=label,program=name,function=f['function'],offset=int(offset,16),bytes=''.join(encoded.split()),instruction=asm))
   assert sum(len(i['bytes'])//2 for i in instructions)==len(body)
   native.extend(instructions)
   code.append(dict(run=label,program=name,function=f['function'],bpf_slots=end-start,jit_bytes=f['jit_bytes'],native_instructions=len(instructions),native_comparisons=sum(i['instruction'].split()[0] in ['cmp','test'] for i in instructions),native_calls=sum(i['instruction'].startswith('call') for i in instructions),static_gs_adds=sum('%gs:' in i['instruction'] and i['instruction'].startswith('add') for i in instructions),bpf_static_calls=sum((op[0]&0xf0)==0x80 and (op[0]&7)==5 for op in bytecode),bpf_spill_stores=sum(op[0] in [0x7b,0x63] and (op[1]&15)==10 for op in bytecode)))
for name,rs in [('samples',samples),('loads',loads),('checks',checks),('summary',summary),('code',code),('native-instructions',native),('host-controls',controls),('authority',authorities)]:table(name,rs)
table('counts',[dict(originals=827,compiled=778,admitted=283,rejected=337,not_reached=158,uncompiled=49,new_body_admissions=0,source='sched-percpu-array-checks/counts.csv',scope='retained complete cut; this step only measures fixtures')])
table('route-comparison',[dict(compiler='1b25d387c',compiled=562,proof_admitted=118,checked_admitted=217,pure_proof_comparison=True),dict(compiler='fab7fa73a',compiled=778,proof_admitted='',wk_existing_checks_admitted=271,checked_admitted=283,pure_proof_comparison=False)])
print('timed calls',sum(int(r['count']) for r in samples),'successful program loads',len(loads),'controls',len(checks))
print(json.dumps(summary,indent=2));print(json.dumps(code,indent=2))
