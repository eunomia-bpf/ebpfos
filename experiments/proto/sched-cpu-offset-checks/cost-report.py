#!/usr/bin/env python3
"""Price the CPU-range branch with the same real per-CPU helper in each form."""
import argparse,collections,csv,gzip,hashlib,io,json,re,statistics,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve();guest=raw/'cost/kvm/cost'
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
samples=rows(guest/'samples.csv.gz');assert len(samples)==1134
paired=collections.defaultdict(dict);groups=collections.defaultdict(list)
for r in samples:
 copy,count,round_=map(int,[r['copy'],r['count'],r['round']]);assert count in [128,1024]
 value=int(r['total_ns'])/count;key=(copy,count,round_);assert r['arm'] not in paired[key]
 paired[key][r['arm']]=value;groups[(copy,count,r['arm'])].append(value)
assert len(paired)==378 and all(set(v)=={'proof','checked','twin'} for v in paired.values())
summary=[];differences=[]
for (copy,count,arm),v in sorted(groups.items()):
 assert len(v)==63
 summary.append(dict(copy=copy,count=count,arm=arm,windows=len(v),median_ns=statistics.median(v),p95_ns=q(v,.95),p99_ns=q(v,.99),max_ns=max(v),scope='call-window averages; not individual-call tails'))
for copy in range(3):
 for count in [128,1024]:
  vs=[v for k,v in paired.items() if k[:2]==(copy,count)]
  for arm,base in [('checked','proof'),('twin','proof'),('checked','twin')]:
   delta=[v[arm]-v[base] for v in vs]
   differences.append(dict(copy=copy,count=count,arm=arm,reference=base,pairs=len(delta),median_added_ns=statistics.median(delta),p95_added_ns=q(delta,.95),p99_added_ns=q(delta,.99),scope='paired call-window averages; timer and placement retained'))
loads=rows(guest/'loads.csv.gz');assert len(loads)==36
positive=[r for r in loads if r['mode']=='positive'];negative=[r for r in loads if r['mode']=='negative']
assert len(positive)==33 and len(negative)==3
assert all(int(r['rc'])==0 and int(r['functions'])==2 and int(r['verified'])>0 for r in positive)
verdicts=[]
for r in negative:
 assert int(r['rc'])<0
 log=text(guest/(r['copy']+'-'+r['program']+'.verifier.gz'));assert 'truncated' not in log.lower()
 wanted='scalar exceeds declared global maximum 7'
 assert wanted in log,(wanted,log[-2000:])
 verdicts.append(dict(copy=r['copy'],control=r['program'],refusal=next(line for line in log.splitlines() if wanted in line)))
checks=rows(guest/'checks.csv.gz');assert len(checks)==15 and all(r['result']==r['expected'] for r in checks)
assert sum(r['result']=='0' for r in checks)==9
assert sum(r['result']==str((1<<32)-34) for r in checks)==6
code=[];native=[];bpf_rows=[];worker_bodies={};audit=raw/'work/audit';audit.mkdir(exist_ok=True)
for name in ['proof_short','checked_short','twin_short','proof_long','checked_long','twin_long']:
 functions=rows(guest/(name+'.csv.gz'));assert len(functions)==2
 bpf=gzip.decompress((guest/(name+'.bpf.gz')).read_bytes());jit=gzip.decompress((guest/(name+'.jit.gz')).read_bytes())
 for n,f in enumerate(functions):
  start=int(f['bpf_offset']);end=int(functions[n+1]['bpf_offset']) if n+1<len(functions) else len(bpf)//8
  ops=[struct.unpack_from('<BBhi',bpf,k*8) for k in range(start,end)]
  bpf_rows.extend(dict(program=name,function=f['function'],slot=k,opcode=hex(op[0]),dst=op[1]&15,src=op[1]>>4,offset=op[2],immediate=op[3]) for k,op in enumerate(ops))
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
  native.extend(instructions);calls=[op for op in ops if op[0]==0x85]
  code.append(dict(program=name,function=f['function'],bpf_slots=len(ops),jit_bytes=len(body),x86_instructions=len(instructions),bpf_calls=len(calls),bpf_direct_calls=sum(op[1]>>4==1 for op in calls),bpf_stack_stores=sum(op[0] in [0x7b,0x63,0x6b,0x73] and op[1]&15==10 for op in ops),bpf_byte_loads=sum(op[0]==0x71 for op in ops),x86_conditional_branches=sum(i['instruction'].startswith('j') and not i['instruction'].startswith('jmp') for i in instructions),jit_sha256=hashlib.sha256(body).hexdigest()))
  if n==0:
   assert sum(op[1]>>4==1 for op in calls)==2
   assert any(op[0]&7 in [5,6] and op[2]<0 for op in ops)
  else:
   assert len(calls)==1 and sum(op[0]==0x61 for op in ops)==1
   worker_bodies[name]=bpf[start*8:end*8]
assert worker_bodies['proof_short']==worker_bodies['twin_short']==worker_bodies['proof_long']==worker_bodies['twin_long']
assert worker_bodies['checked_short']==worker_bodies['checked_long']
limits=[]
for path in [*guest.glob('*.verifier.gz')]:
 log=text(path);assert 'truncated' not in log.lower()
 for processed,limit in re.findall(r'processed (\d+) insns \(limit (\d+)\)',log):
  assert int(limit)==1_000_000
  limits.append(dict(log=path.name,processed=processed,limit=limit))
assert limits
fixture=json.loads(text(raw/'cost/recipe.gz').split('\n',1)[1]);assert fixture['field']=='cpu_number' and fixture['bytes']==4 and fixture['volatile']
attempts=[dict(attempt='cost-fixture-incomplete-debug-type.gz',scope='host build; no KVM',diagnostic='DILocation needs its declaring DebugInfoMetadata header')]
for name,data in [('cost-samples',samples),('cost-summary',summary),('cost-paired',differences),('cost-loads',loads),('cost-checks',checks),('cost-negative-controls',verdicts),('cost-code',code),('cost-jit-instructions',native),('cost-bpf-instructions',bpf_rows),('cost-verifier-limits',limits),('cost-attempts',attempts),('cost-field',[fixture])]:table(name,data)
print('calls',sum(int(r['count']) for r in samples),'windows',len(samples),'loads',len(positive),'refusals',len(negative))
print(json.dumps(differences,indent=2));print(json.dumps([r for r in code if r['function'].startswith('cpu_')],indent=2))

# External helper-call displacements differ with each loaded address. Retain
# exact bytes, and compare a separate view with only that relocation removed.
views={};identities=[]
for name in ['proof_short','checked_short','twin_short','proof_long','checked_long','twin_long']:
 selected=[r for r in native if r['program']==name and r['function'].startswith('cpu_')]
 encoded=[r['bytes'] if not r['bytes'].startswith('e8') else 'e800000000' for r in selected]
 views[name]=encoded
 identities.append(dict(program=name,x86_instructions=len(selected),helper_call_relocations=sum(r['bytes'].startswith('e8') for r in selected),jit_without_helper_call_relocation_sha256=hashlib.sha256(''.join(encoded).encode()).hexdigest(),scope='exact instruction table retains original displacement; BPF comparison uses exact bytes'))
assert views['proof_short']==views['twin_short']==views['proof_long']==views['twin_long']
assert views['checked_short']==views['checked_long']
table('cost-code-identity',identities)
