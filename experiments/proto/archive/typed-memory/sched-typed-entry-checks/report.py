#!/usr/bin/env python3
"""Keep newly exposed body checks separate from stronger input preconditions."""
import argparse,collections,csv,gzip,io,json,re,struct,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import verdicts
from verifier_diagnostics import verifier_failure
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve()
read=lambda p:json.load(gzip.open(p,'rt'))
def table(name,data):
 data=list(data);assert data,name
 with (HERE/(name+'.csv')).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n');w.writeheader();w.writerows(data)
 assert (HERE/(name+'.csv')).stat().st_size<=1_000_000
old=list(csv.DictReader((HERE / '../sched-memory-use-null-checks/functions.csv').open()));assert len(old)==827
proof_reference={r['function']:r for r in csv.DictReader((HERE / '../sched-matched-proof-checks/functions.csv').open())}
assert all(r['proof']==proof_reference[r['function']]['proof'] for r in old)
selected={r['function']:r for r in read(raw/'selection.json.gz')};assert len(selected)==20
arms=['old','producer','contract','both','proof'];loads=[];named=[];preparations=[];index={}
def failure(log):
 message,instruction=verifier_failure(log)
 if message.startswith('no terminating verifier diagnostic'):
  found=re.findall(r'^R\d+ tried to subtract pointer from scalar$',log,re.M)
  if found:message=found[-1]
 return message,instruction
for arm in arms:
 prep={read(p)['id']:read(p) for p in (raw/arm/'preparation').glob('*')};assert len(prep)==20
 preparations.extend(dict(arm=arm,id=r['id'],function=r['function'],rc=r['rc'],members=len(r['members']),elf_functions=r.get('elf_functions',''),cause=r.get('cause','')) for r in prep.values());done=set()
 for archive in sorted((raw/arm/'kvm').glob('*.tar.gz')):
  with tarfile.open(archive) as t:data={m.name.removeprefix('./'):t.extractfile(m).read() for m in t if m.isfile()}
  for filename,blob in data.items():
   if not filename.endswith('.json') or not filename[:-5].isdigit():continue
   number=int(filename[:-5]);assert number not in done;done.add(number);r=json.loads(blob);log=data[filename[:-5]+'.verifier'].decode(errors='replace')
   checks=verdicts(log,bool(r['rc']),failure);named.extend(dict(arm=arm,load_id=number,**c) for c in checks)
   stop=(failure(log)[0] or failure(data.get(filename[:-5]+'.libbpf',b'').decode(errors='replace'))[0]) if r['rc'] else ''
   root=prep[number]['function'];own=next((c for c in checks if c['function']==root),None)
   stats=re.findall(r'processed (\d+) insns \(limit (\d+)\)',log);assert all(limit=='1000000' for _,limit in stats);assert not r['verifier_log_full']
   row=dict(arm=arm,id=number,function=root,rc=r['rc'],stage=r['stage'],slots=r['load_instructions'],functions=r['global_functions'],own=own['verdict'] if own else 'not_checked',own_cause=own.get('message',own.get('diagnostic_note','')) if own else '',first_stop=stop,processed=stats[-1][0] if stats else '',limit=stats[-1][1] if stats else '',truncated=r['verifier_log_full'],raw=str(archive.relative_to(ROOT)))
   loads.append(row);index[(arm,root)]=row
 assert done=={i for i,r in prep.items() if not r['rc']}
 for r in prep.values():
  if r['rc']:index[(arm,r['function'])]=dict(own='not_checked',own_cause=r.get('cause',''),first_stop=r.get('cause',''))
for name,r in selected.items():assert index[('old',name)]['own']==r['after'],(name,index[('old',name)],r['after'])
table('loads',loads);table('named-checks',named);table('preparations',preparations)
rows=[]
for name,r in selected.items():
 row=dict(id=r['id'],function=name,prior=r['after'],prior_cause=r['after_cause'])
 for arm in arms:
  x=index[(arm,name)];row[arm]=x['own'];row[arm+'_cause']='' if x['own']=='admitted' else x.get('own_cause') or x.get('first_stop','');row[arm+'_load_stop']=x.get('first_stop','')
 rows.append(row)
table('selected',rows)
table('summary',[dict(arm=arm,selected=20,preparation_failures=sum(r['arm']==arm and bool(r['rc']) for r in preparations),fresh_loads=sum(r['arm']==arm for r in loads),complete_programs=sum(r['arm']==arm and not r['rc'] for r in loads),**{v:sum(index[(arm,name)]['own']==v for name in selected) for v in ['admitted','rejected','not_checked']}) for arm in arms])
# Only selected roots get new contracts. Keep the other807 recorded verdicts;
# this is independent body evidence, never one complete827-function object.
functions=[]
for r in old:
 row=dict(id=r['id'],function=r['function'],kind=r['kind'],compiled=r['compiled'],old_proof=r['proof'],old_checked=r['after'])
 for arm,reference in [('proof','proof'),('both','after')]:
  x=index[(arm,r['function'])] if r['function'] in selected else None
  recorded_cause=proof_reference[r['function']]['proof_cause'] if arm=='proof' else r.get('after_cause','')
  row[arm]=x['own'] if x else r[reference];row[arm+'_cause']=('' if x['own']=='admitted' else x.get('own_cause') or x.get('first_stop','')) if x else ('' if r[reference]=='admitted' else recorded_cause)
  row[arm+'_origin']='fresh root check with checked object interface' if x else 'unchanged recorded body witness or exclusion'
 functions.append(row)
table('functions',functions)
table('counts',[dict(form=label,originals=827,compiled=778,**{v:sum(r[key]==v for r in functions) for v in ['admitted','rejected','not_checked','not_compiled']},new_real_entries=0,scope='independent named body checks; typed root preconditions and caller changes kept separate') for key,label in [('old_proof','recorded proof control'),('old_checked','recorded explicit checks'),('proof','proof plus checked typed entries'),('both','explicit checks plus checked typed entries')]])
table('entry-stops',[dict(cause=re.sub(r' \[\d+\]','',cause),functions=count) for cause,count in collections.Counter(re.sub(r' \[\d+\]','',r['after_cause']) for r in old if r['after']=='not_checked').most_common()])
contracts=[]
for arm in ['contract','both','proof']:
 for path in (raw/arm/'contracts').glob('*'):
  r=read(path)
  for arg in r['arguments']:contracts.append(dict(arm=arm,function=r['function'],**arg,runtime_instructions_added=r['runtime_instructions_added']))
table('contracts',contracts)
# Actual ELF function bytes separate interface metadata from machine work.
def symbols(blob):
 assert blob[:6]==b'\x7fELF\x02\x01';offset=struct.unpack_from('<Q',blob,40)[0];size,count=struct.unpack_from('<HH',blob,58);sections=[struct.unpack_from('<IIQQQQIIQQ',blob,offset+n*size) for n in range(count)];result={}
 for section in sections:
  if section[1]!=2:continue
  names_sec=sections[section[6]];names=blob[names_sec[4]:names_sec[4]+names_sec[5]]
  for pos in range(section[4],section[4]+section[5],section[9]):
   name,info,_,defined,address,length=struct.unpack_from('<IBBHQQ',blob,pos)
   if info&15==2 and defined:
    name=names[name:].split(b'\0',1)[0].decode();sec=sections[defined];result[name]=blob[sec[4]+address:sec[4]+address+length]
 return result
code=[]
for name,r in selected.items():
 bodies={}
 for arm in arms:
  path=raw/arm/'load-objects'/(r['id']+'.o.gz')
  if path.exists():bodies[arm]=symbols(gzip.decompress(path.read_bytes()))[name]
 for arm,body in bodies.items():code.append(dict(function=name,arm=arm,elf_bpf_slots=len(body)//8,identical_root_bytes_to_old=body==bodies.get('old'),scope='ELF before normal checking/JIT; not a latency estimate'))
table('code',code)
assert (raw/'old/field-authority.tsv.gz').read_bytes()==(raw/'both/field-authority.tsv.gz').read_bytes()
table('verification-scope',[dict(fresh_loads=len(loads),maximum_processed=max(int(r['processed']) for r in loads if r['processed']),unchanged_instruction_limit=1000000,maximum_elf_functions=max(int(r['elf_functions']) for r in preparations if r['elf_functions']),new_field_permissions=0,timed_calls=0,executed_scheduler_bodies=0)])
table('attempts',[dict(stage='host C++ build',failure='instructions() iterator lacked its declaring header',fix='include llvm/IR/InstIterator.h',execution='none; compilation stopped')])
print(json.dumps([r for r in csv.DictReader((HERE/'summary.csv').open())],indent=2));print((HERE/'counts.csv').read_text())

binary=read(raw/'binary-contracts.json.gz');callers=read(raw/'caller-inputs.json.gz');assert len(binary)==205 and len(callers)==100
table('binary-contracts',binary);table('caller-inputs',callers)
views={arm:{(r['function'],r['argument']):{k:v for k,v in r.items() if k!='arm'} for r in binary if r['arm']==arm} for arm in arms}
assert views['old']==views['producer'] and views['contract']==views['both']
differences=[]
for arm,base in [('both','old'),('proof','both')]:
 for k,r in views[arm].items():
  before=views[base][k]
  if before!=r:differences.append(dict(arm=arm,reference=base,function=k[0],argument=k[1],before_tags=before['tags'],after_tags=r['tags'],before_pointee=before['pointee_name'],after_pointee=r['pointee_name']))
assert sum(r['arm']=='both' for r in differences)==12
assert [(r['function'],r['argument']) for r in differences if r['arm']=='proof']==[('switched_to_fair','1')]
table('contract-differences',differences)
negative=[]
for archive in sorted((raw/'negative/kvm').glob('*.tar.gz')):
 with tarfile.open(archive) as t:data={m.name.removeprefix('./'):t.extractfile(m).read() for m in t if m.isfile()}
 for number in [3998,4025]:
  r=json.loads(data[str(number)+'.json']);log=data[str(number)+'.verifier'].decode();assert r['rc']<0 and 'R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_' in log
  assert not verdicts(log,True,failure) and not r['verifier_log_full']
  negative.append(dict(id=number,function=next(r['function'] for r in old if int(r['id'])==number),rc=r['rc'],caller_refused_before_body=True,cause='R1 map_value cannot satisfy checked typed kernel-object argument',scope='same nominal record size and BTF layout; no origin or lifetime',raw=str(archive.relative_to(ROOT))))
assert len(negative)==2;table('negative',negative)
# Every root instruction is retained by the interface-only change.
assert all(r['identical_root_bytes_to_old'] for r in code if r['arm'] in ['producer','contract','both'])
assembly=[]
for name in ['sched_idle_set_state','task_woken_rt']:
 number=selected[name]['id']
 for arm in ['both','proof']:
  body=symbols(gzip.decompress((raw/arm/'load-objects'/(number+'.o.gz')).read_bytes()))[name]
  for slot in range(len(body)//8):
   opcode,registers,offset,immediate=struct.unpack_from('<BBhi',body,slot*8)
   assembly.append(dict(function=name,arm=arm,slot=slot,opcode=hex(opcode),dst=registers&15,src=registers>>4,offset=offset,immediate=immediate))
table('instructions',assembly)

table('kinds',[dict(kind=kind,originals=sum(r['kind']==kind for r in functions),old_proof=sum(r['kind']==kind and r['old_proof']=='admitted' for r in functions),old_checked=sum(r['kind']==kind and r['old_checked']=='admitted' for r in functions),proof=sum(r['kind']==kind and r['proof']=='admitted' for r in functions),checked=sum(r['kind']==kind and r['both']=='admitted' for r in functions)) for kind in sorted({r['kind'] for r in functions})])
costs=[dict(check='checked typed formal',min_added_ns='',max_added_ns='',timed_calls=0,extra_root_elf_bpf_slots=0,source='code.csv',scope='same root instruction bytes; checked during load; no latency measurement')]
for r in csv.DictReader((HERE / '../sched-memory-use-null-checks/prior-check-costs.csv').open()):
 if r['check']=='iteration budget':continue
 costs.append(dict(check=r['check'],min_added_ns=r['paired_median_min_ns'],max_added_ns=r['paired_median_max_ns'],timed_calls='',extra_root_elf_bpf_slots='',source=r['source'],scope=r['scope']+'; prior window averages, not additive whole-body prices'))
for r in csv.DictReader((HERE / '../../performance/sched-budget-cold-remainder/costs.csv').open()):
 costs.append(dict(check='stock iteration budget n='+r['iterations'],min_added_ns=r['checked_minus_proof_copy_min_ns'],max_added_ns=r['checked_minus_proof_copy_max_ns'],timed_calls='',extra_root_elf_bpf_slots='',source='sched-budget-cold-remainder/costs.csv',scope='same-image register fixture; 256-call averages; identical-code variation retained; not scheduler-body timing'))
table('cost-scope',costs)
