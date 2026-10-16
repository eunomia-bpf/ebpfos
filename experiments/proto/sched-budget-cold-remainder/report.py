#!/usr/bin/env python3
"""Report stock-budget fast-path costs separately from scheduler admissions."""
import argparse,collections,csv,gzip,hashlib,io,json,re,statistics,struct,subprocess,tarfile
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
samples=rows(guest/'samples.csv.gz');assert len(samples)==4725
paired=collections.defaultdict(dict);groups=collections.defaultdict(list)
for r in samples:
 copy,n,round_=map(int,[r['copy'],r['iterations'],r['round']]);assert int(r['count'])==256 and n in [0,1,2,8,64]
 value=int(r['total_ns'])/256;key=(copy,n,round_);assert r['arm'] not in paired[key]
 paired[key][r['arm']]=value;groups[(copy,n,r['arm'])].append(value)
assert len(paired)==945 and all(set(v)=={'proof','checked','cold','twin','sunk'} for v in paired.values())
summary=[];differences=[]
for (copy,n,arm),v in sorted(groups.items()):
 assert len(v)==63
 summary.append(dict(copy=copy,iterations=n,arm=arm,windows=len(v),median_ns=statistics.median(v),p95_ns=q(v,.95),p99_ns=q(v,.99),max_ns=max(v),scope='256-call window averages; not individual-call tails'))
for copy in range(3):
 for n in [0,1,2,8,64]:
  vs=[v for k,v in paired.items() if k[:2]==(copy,n)]
  for arm,base in [('checked','proof'),('cold','proof'),('cold','checked'),('sunk','proof'),('sunk','checked'),('sunk','cold'),('twin','proof')]:
   delta=[v[arm]-v[base] for v in vs]
   differences.append(dict(copy=copy,iterations=n,arm=arm,reference=base,pairs=len(delta),median_added_ns=statistics.median(delta),p95_added_ns=q(delta,.95),p99_added_ns=q(delta,.99),scope='paired call-window averages; timer and placement retained'))
loads=rows(guest/'loads.csv.gz');assert len(loads)==156
positive=[r for r in loads if r['mode']=='positive'];negative=[r for r in loads if r['mode']=='negative'];stress=[r for r in loads if r['mode']=='stress']
assert len(positive)==150 and len(negative)==3 and len(stress)==3
for r in [*positive,*stress]:
 expected=3 if r['program'].startswith(('cold_','sunk_')) or r['program'] in ['stress_cold','stress_sunk'] else 2
 assert int(r['rc'])==0 and int(r['functions'])==expected and int(r['verified'])>0
for r in negative:
 assert int(r['rc'])<0
 log=text(guest/(r['copy']+'-bad_bound.verifier.gz'));assert 'scalar exceeds declared global maximum 128' in log
checks=rows(guest/'checks.csv.gz');assert len(checks)==78 and all(r['result']==r['expected'] for r in checks)
assert sum(r['result']=='1' for r in checks)==75
assert sum(r['result']==str((1<<32)-110) for r in checks)==3
code=[];native=[];bpf_rows=[];worker_bodies={};audit=raw/'work/audit';audit.mkdir(exist_ok=True)
for n in [0,1,2,8,64]:
 for arm in ['proof','checked','cold','twin','sunk']:
  name=arm+'_'+str(n);functions=rows(guest/(name+'.csv.gz'));assert len(functions)==(3 if arm in ['cold','sunk'] else 2)
  bpf=gzip.decompress((guest/(name+'.bpf.gz')).read_bytes());jit=gzip.decompress((guest/(name+'.jit.gz')).read_bytes())
  for index,f in enumerate(functions):
   start=int(f['bpf_offset']);end=int(functions[index+1]['bpf_offset']) if index+1<len(functions) else len(bpf)//8
   ops=[struct.unpack_from('<BBhi',bpf,k*8) for k in range(start,end)]
   bpf_rows.extend(dict(program=name,function=f['function'],slot=k,opcode=hex(op[0]),dst=op[1]&15,src=op[1]>>4,offset=op[2],immediate=op[3]) for k,op in enumerate(ops))
   body=jit[int(f['jit_offset']):int(f['jit_offset'])+int(f['jit_bytes'])];path=audit/(name+'-'+str(index)+'.bin');path.write_bytes(body)
   disassembly=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','--insn-width=16',path],text=True)
   (raw/(name+'-'+str(index)+'-jit.gz')).write_bytes(gzip.compress(disassembly.encode(),mtime=0))
   instructions=[]
   for line in disassembly.splitlines():
    m=re.match(r'\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}\s+)+)\s*(\S.*)$',line)
    if m:
     offset,encoded,asm=m.groups();instructions.append(dict(program=name,function=f['function'],offset=int(offset,16),bytes=''.join(encoded.split()),instruction=asm))
   assert sum(len(i['bytes'])//2 for i in instructions)==len(body)
   native.extend(instructions);calls=[op for op in ops if op[0]==0x85]
   initializers=sum(op[0]==0x7a and op[1]&15==10 and op[3]==65535 for op in ops)
   stackstores=sum(op[0] in [0x7a,0x7b,0x62,0x63,0x6b,0x73] and op[1]&15==10 for op in ops)
   code.append(dict(program=name,function=f['function'],bpf_slots=len(ops),jit_bytes=len(body),x86_instructions=len(instructions),bpf_calls=len(calls),bpf_direct_calls=sum(op[1]>>4==1 for op in calls),budget_counter_initializers=initializers,bpf_stack_stores=stackstores,x86_conditional_branches=sum(i['instruction'].startswith('j') and not i['instruction'].startswith('jmp') for i in instructions),jit_sha256=hashlib.sha256(body).hexdigest()))
   if index==0:
    assert sum(op[1]>>4==1 for op in calls)==2 and initializers==0
    assert any(op[0]&7 in [5,6] and op[2]<0 for op in ops)
   elif f['function'] in ['loop_before','loop_before_twin']:
    assert not calls and initializers==0;worker_bodies[name]=body
   elif f['function'] in ['loop_cold','loop_cold_sunk']:assert initializers==0 and sum(op[1]>>4==1 for op in calls)==1
   elif f['function'] in ['loop_checked','loop_remainder','loop_remainder_sunk']:assert initializers==1
   else:raise AssertionError(f)
for n in [0,1,2,8,64]:assert worker_bodies['proof_'+str(n)]==worker_bodies['twin_'+str(n)]
limits=[]
for path in guest.glob('*.verifier.gz'):
 log=text(path);assert 'truncated' not in log.lower()
 for processed,limit in re.findall(r'processed (\d+) insns \(limit (\d+)\)',log):
  assert int(limit)==1_000_000;limits.append(dict(log=path.name,processed=processed,limit=limit))
assert limits
shape=json.loads(text(raw/'shape.gz').split('\n',1)[1]);assert shape['peeled_iterations']==1 and shape['loop_inputs']==3 and shape['helper_arguments']==4 and shape['output_slot_bytes']==8 and shape['stock_budget_backedges']==3 and shape['sunk_output_stores']==1
costs=[]
for n in [0,1,2,8,64]:
 row=dict(iterations=n)
 for arm,base in [('checked','proof'),('cold','proof'),('cold','checked'),('sunk','proof'),('sunk','checked'),('sunk','cold'),('twin','proof')]:
  values=[float(r['median_added_ns']) for r in differences if int(r['iterations'])==n and r['arm']==arm and r['reference']==base]
  row[arm+'_minus_'+base+'_copy_min_ns']=min(values) if values else '';row[arm+'_minus_'+base+'_copy_max_ns']=max(values) if values else ''
 costs.append(row)
for name,data in [('samples',samples),('summary',summary),('paired',differences),('costs',costs),('loads',loads),('checks',checks),('code',code),('native-instructions',native),('bpf-instructions',bpf_rows),('verifier-limits',limits),('shape',[shape]),('counts',[dict(originals=827,compiled=778,proof_admitted=150,checked_admitted=286,rejected=337,not_checked=155,not_compiled=49,new_admissions_this_cost_step=0,source='sched-memory-use-null-checks/counts.csv')]),('attempts',[dict(stage='shape verification',failure='outlined helper loop metadata retained former debug subprogram',fix='strip helper debug descriptions, then describe actual status ABI and all scalar/output parameters',execution='none; host verifyModule stopped'),dict(stage='sunk output-store candidate',failure='worker debug description incorrectly marked external function local; sunk_64 refuses at1000001 instructions in caller context',fix='preserve actual IR global/static linkage in BTF; check consumed linkage before load',execution='no valid timing; failed KVM transport retained'),dict(stage='candidate diagnostic reader',failure='sunk_64 excluded to examine other callers; sunk_0 function-count assertion exposes static specialization',fix='repair actual linkage and restore all original callers, rather than dropping the refusing case',execution='no timed windows')])]:table(name,data)
print('timed calls',sum(int(r['count']) for r in samples),'windows',len(samples),'loads',len(positive)+len(stress),'refusals',len(negative))
print(json.dumps(costs,indent=2));print(json.dumps([r for r in code if r['program'].endswith('_0')],indent=2))

# Attribute every instruction in four representative caller paths. These
# offsets describe the dumped image, not a transformation or bytecode patch.
origins=[]
for r in native:
 program,function=r['program'],r['function'];offset=int(r['offset'])
 if program not in ['proof_0','checked_0','cold_0','sunk_0']:continue
 category='';note=''
 if function==program:
  if offset in [0x2e,0x51]:category='measurement clock boundary';note='two native clock-helper calls per256-call window, outside worker'
  elif offset==0x38:category='timed direct worker call';note='one direct BPF E8 call per iteration; common to all forms'
  elif offset==0x36:category='timed argument setup';note='pass constant zero to worker; common to all forms'
  elif 0x33<=offset<=0x4e:category='timed measurement loop';note='checksum, count, branches and two per-window register saves'
  else:category='measurement caller outside interval';note='ordinary entry/return, saves, validation call or result check'
 elif offset<=0x10 or r['instruction'] in ['leave','ret']:
  category='ordinary JIT entry/return';note='IBT, patchable entry and frame; also present in unchecked worker'
 elif function=='loop_before':
  category='source register loop';note='seed, input conversion, recurrence or source loop condition'
 elif function=='loop_checked':
  if offset in [0x14,0x1b,0x23]:category='stock budget frame/setup';note='16-byte private frame; counter65535 and deferred timestamp0'
  elif 0x5d<=offset<=0x7b:
   category='stock budget rare clock refresh' if offset in [0x6f,0x76] else 'stock budget back edge';note='rare call is not executed by normal inputs below65535 back edges'
  elif offset in [0x7f,0x81]:category='compiler budget branch trampoline';note='keeps MAY_GOTO near conditional target'
  elif offset in [0x8b,0x92]:category='budget error return';note='return full-width -ETIMEDOUT'
  else:category='source register loop';note='includes shifted induction value and extra add -1 at0x54'
 elif function in ['loop_cold','loop_cold_sunk']:
  if offset==0x14:category='outlined result frame';note='8-byte caller-private output cell; no input-state stores'
  elif 0x33<=offset<=0x44:category='outlined call arguments';note='index, current result, limit and output address; one direct call'
  elif 0x49<=offset<=0x56:category='outlined status/error';note='test status before reading output; return -ETIMEDOUT on failure'
  elif offset==0x58:category='outlined result read';note='read initialized cell only on success'
  else:category='peeled source/branch';note='zero- and one-iteration branches plus constant first recurrence'
 elif function in ['loop_remainder','loop_remainder_sunk']:
  sunk=function.endswith('_sunk')
  if offset in [0x14,0x1b,0x23]:category='stock budget frame/setup';note='identical ordinary budget setup in remaining-loop helper'
  elif offset==(0x7d if sunk else 0x45):category='compiler output store';note='once on success' if sunk else 'every remaining iteration'
  elif (0x51 if sunk else 0x55)<=offset<=(0x6f if sunk else 0x73):
   category='stock budget rare clock refresh' if offset in ([0x63,0x6a] if sunk else [0x67,0x6e]) else 'stock budget back edge';note='same counter and timeout as whole-loop checked form'
  elif offset in ([0x73,0x75] if sunk else [0x77,0x79]):category='compiler budget branch trampoline';note='unchanged timeout path'
  elif offset in [0x85,0x8a]:category='budget error return';note='separate32-bit status; output not observed on failure'
  elif offset==0x81:category='outlined success status';note='return zero after initialized output'
  else:category='remaining source loop';note='same recurrence and induction; scalar inputs in registers'
 else:raise AssertionError(r)
 assert category
 origins.append(dict(**r,origin=category,note=note))
table('instruction-origins',origins)
assert len(origins)==372,len(origins)
parts=[('stock budget frame/setup',3,'allocate16B and initialize counter/timestamp'),('stock counter back edge',7,'load,test,branch,decrement,test,branch,store'),('rare clock refresh',2,'offset argument and direct timer call'),('compiler branch trampoline',2,'normal and failure branches around near escape'),('additional loop-control branch',1,'conditional exit plus explicit repeat versus bound branch'),('shifted-index correction',1,'additional add -1 at checked worker0x54'),('budget error return',2,'error value and jump to shared return')]
body_count=lambda program,function:next(r['x86_instructions'] for r in code if r['program']==program and r['function']==function)
assert sum(n for _,n,_ in parts)==body_count('checked_0','loop_checked')-body_count('proof_0','loop_before')
table('extra-instructions',[dict(origin=origin,added_static_x86_instructions=n,note=note) for origin,n,note in parts])

# Retain the completed first four-arm run separately; never pair across guests.
if (raw/'initial/extracts.tar.gz').exists():
 with tarfile.open(raw/'initial/extracts.tar.gz','r:gz') as archive:
  for member in archive.getmembers():
   if member.isfile() and member.name.endswith('.csv'):
    data=archive.extractfile(member).read();assert len(data)<=1_000_000
    (HERE/('initial-'+Path(member.name).name)).write_bytes(data)
