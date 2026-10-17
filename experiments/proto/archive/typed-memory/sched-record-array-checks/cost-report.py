#!/usr/bin/env python3
"""Price the CPU-range branch with the same real per-CPU helper in each form."""
import argparse,collections,csv,gzip,hashlib,io,json,re,statistics,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve();guest=raw/'kvm/cost'
def text(path):return gzip.decompress(path.read_bytes()).decode()
def rows(path):return list(csv.DictReader(io.StringIO(text(path))))
def table(name,data):
 data=list(data);assert data,name
 with (HERE/(name+'.csv')).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n');w.writeheader();w.writerows(data)
 assert (HERE/(name+'.csv')).stat().st_size<=1_000_000
q=lambda v,p:sorted(v)[int(p*(len(v)-1))]
assert text(guest/'control.rc.gz').strip()=='0'
assert all(text(guest/(n+'.gz')).strip()=='tsc' for n in ['clock-before','clock-after'])
assert not any(s in text(guest/'kernel.log.gz') for s in ['Oops:','Kernel panic'])
samples=rows(guest/'samples.csv.gz');assert len(samples)==3402
paired=collections.defaultdict(dict);groups=collections.defaultdict(list)
for r in samples:
 copy,index,count,round_=map(int,[r['copy'],r['index'],r['count'],r['round']]);assert count in [128,1024]
 value=int(r['total_ns'])/count;key=(copy,index,count,round_);assert r['arm'] not in paired[key]
 paired[key][r['arm']]=value;groups[(copy,index,count,r['arm'])].append(value)
assert len(paired)==1134 and all(set(v)=={'proof','checked','twin'} for v in paired.values())
summary=[];differences=[]
for (copy,index,count,arm),v in sorted(groups.items()):
 assert len(v)==63
 summary.append(dict(copy=copy,index=index,count=count,arm=arm,windows=len(v),median_ns=statistics.median(v),p95_ns=q(v,.95),p99_ns=q(v,.99),max_ns=max(v),scope='call-window averages; not individual-call tails'))
for copy in range(3):
 for index in [0,50,100]:
  for count in [128,1024]:
   vs=[v for k,v in paired.items() if k[:3]==(copy,index,count)]
   for arm,base in [('checked','proof'),('twin','proof'),('checked','twin')]:
    delta=[v[arm]-v[base] for v in vs]
    differences.append(dict(copy=copy,index=index,count=count,arm=arm,reference=base,pairs=len(delta),median_added_ns=statistics.median(delta),p95_added_ns=q(delta,.95),p99_added_ns=q(delta,.99),scope='paired call-window averages; timer and placement retained'))
loads=rows(guest/'loads.csv.gz');assert len(loads)==72
positive=[r for r in loads if r['mode']=='positive'];negative=[r for r in loads if r['mode']=='negative']
assert len(positive)==69 and len(negative)==3
assert all(int(r['rc'])==0 and int(r['functions'])==2 and int(r['verified'])>0 for r in positive)
verdicts=[]
for r in negative:
 assert int(r['rc'])<0
 log=text(guest/(r['copy']+'-'+r['program']+'.verifier.gz'));assert 'truncated' not in log.lower()
 wanted='scalar exceeds declared global maximum 100'
 assert wanted in log,(wanted,log[-2000:])
 verdicts.append(dict(copy=r['copy'],control=r['program'],refusal=next(line for line in log.splitlines() if wanted in line)))
checks=rows(guest/'checks.csv.gz');assert len(checks)==15 and all(r['result']==r['expected'] for r in checks)
assert sum(r['result']=='101' for r in checks)==9
assert sum(r['result']==str((1<<32)-34) for r in checks)==6
code=[];native=[];bpf_rows=[];worker_bodies={};audit=raw/'work/audit';audit.mkdir(exist_ok=True)
for name in [arm+'_'+str(index)+'_'+count for arm in ['proof','checked','twin'] for index in [0,50,100] for count in ['short','long']]:
 functions=rows(guest/(name+'.csv.gz'));assert len(functions)==2
 bpf=gzip.decompress((guest/(name+'.bpf.gz')).read_bytes());jit=gzip.decompress((guest/(name+'.jit.gz')).read_bytes())
 for n,f in enumerate(functions):
  start=int(f['bpf_offset']);end=int(functions[n+1]['bpf_offset']) if n+1<len(functions) else len(bpf)//8
  ops=[struct.unpack_from('<BBhi',bpf,k*8) for k in range(start,end)]
  bpf_rows.extend(dict(program=name,function=f['function'],slot=k,opcode=hex(op[0]),dst=op[1]&15,src=op[1]>>4,offset=op[2],immediate=op[3]) for k,op in enumerate(ops) if name in ['proof_0_short','checked_0_short','twin_0_short'])
  body=jit[int(f['jit_offset']):int(f['jit_offset'])+int(f['jit_bytes'])]
  path=audit/(name+'-'+str(n)+'.bin');path.write_bytes(body)
  disassembly=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','--insn-width=16',path],text=True)
  (raw/(name+'-'+str(n)+'-jit.gz')).write_bytes(gzip.compress(disassembly.encode(),mtime=0))
  instructions=[]
  for line in disassembly.splitlines():
   m=re.match(r'\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}\s+)+)\s*(\S.*)$',line)
   if m:
    offset,encoded,asm=m.groups();instructions.append(dict(program=name,function=f['function'],offset=int(offset,16),bytes=''.join(encoded.split()),instruction=asm))
  assert sum(len(i['bytes'])//2 for i in instructions)==len(body)
  # Keep one complete representative root/worker path per form. Other
  # copies retain size/identity records instead of duplicate instruction rows.
  if name in ['proof_0_short','checked_0_short','twin_0_short']:native.extend(instructions)
  calls=[op for op in ops if op[0]==0x85]
  code.append(dict(program=name,function=f['function'],bpf_slots=len(ops),jit_bytes=len(body),x86_instructions=len(instructions),bpf_calls=len(calls),bpf_direct_calls=sum(op[1]>>4==1 for op in calls),bpf_stack_accesses=sum((op[0]&7==1 and op[1]>>4==10) or (op[0]&7 in [2,3] and op[1]&15==10) for op in ops),jit_sha256=hashlib.sha256(body).hexdigest()))
  if n==0:
   assert sum(op[1]>>4==1 for op in calls)==2
   assert any(op[0]&7 in [5,6] and op[2]<0 for op in ops)
  else:
   assert not calls;worker_bodies[name]=bpf[start*8:end*8]
assert all(worker_bodies[name]==worker_bodies['proof_0_short'] for name in worker_bodies if name.startswith(('proof_','twin_')))
assert all(worker_bodies[name]==worker_bodies['checked_0_short'] for name in worker_bodies if name.startswith('checked_'))
limits=[]
for path in [*guest.glob('*.verifier.gz')]:
 log=text(path);assert 'truncated' not in log.lower()
 for processed,limit in re.findall(r'processed (\d+) insns \(limit (\d+)\)',log):
  assert int(limit)==1_000_000
  limits.append(dict(log=path.name,processed=processed,limit=limit))
assert limits
shape=json.loads(text(raw/'check.gz').split('\n',1)[1]);assert shape['checks']==3 and all(s['cases']==101 for s in shape['sites'])
attempts=[dict(stage='initial host build',scope='small-scalar overlap excluded in final source before KVM; prior build retained under attempts',execution='none'),dict(stage='component-mode fixture',scope='shared read-only map refused exclusive ownership before body checking; ordinary syscall fixture retains bound checks',execution='zero timing samples'),dict(stage='guest retry setup',scope='completed guest working directory already existed; preserve it and allocate a fresh one',execution='host failure before new QEMU'),dict(stage='initial all-ones table',scope='valid timing but non-discriminating element values; preserve full earlier guest/inputs and rerun with values1/51/101 at0/50/100',execution='earlier samples excluded from final cost table')]
for name,data in [('cost-samples',samples),('cost-summary',summary),('cost-paired',differences),('cost-loads',loads),('cost-checks',checks),('cost-negative-controls',verdicts),('cost-code',code),('cost-jit-instructions',native),('cost-bpf-instructions',bpf_rows),('cost-verifier-limits',limits),('cost-attempts',attempts),('cost-field',[dict(array_elements=101,stride=16,field_offset=8,bytes=8,volatile=True,scope='read-only fixture; not source scheduler storage')])]:table(name,data)
print('calls',sum(int(r['count']) for r in samples),'windows',len(samples),'loads',len(positive),'refusals',len(negative))
print(json.dumps(differences,indent=2));print(json.dumps([r for r in code if r['function'].startswith('array_')],indent=2))

# Exact BPF worker equality covers all eighteen loaded caller variants.
table('cost-code-identity',[dict(program=name,worker_sha256=hashlib.sha256(body).hexdigest(),scope='copy0; exact loaded worker BPF bytes including its map binding') for name,body in worker_bodies.items()])

table("cost-counts",[dict(timed_calls=sum(int(r["count"]) for r in samples),windows=len(samples),copies=3,positive_programs=len(positive),negative_programs=len(negative),value_and_error_controls=len(checks),program_class="ordinary sleepable syscall; shared read-only private table",scheduler_body_calls=0)])
