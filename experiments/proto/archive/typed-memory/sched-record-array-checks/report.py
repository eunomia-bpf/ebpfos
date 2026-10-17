#!/usr/bin/env python3
"""Compare checked CPU selection with retained ordinary body checks."""
import argparse,collections,csv,gzip,json,re,struct,sys,tarfile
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
old={r['function']:r for r in csv.DictReader((HERE / '../sched-cpu-offset-checks/functions.csv').open())};assert len(old)==827
witnesses={r['function']:r for r in csv.DictReader((HERE / '../sched-cpu-offset-checks/functions.csv').open())}
typed={r['function'] for r in csv.DictReader((HERE / '../sched-typed-entry-checks/selected.csv').open())}
affected=set(read(raw/'affected.json.gz')['affected']);shapes={read(p)['function']:read(p) for p in (raw/'rows').glob('*')};assert len(shapes)==778
changed=set(read(raw/'affected.json.gz')['changed']);loads=[];named=[];preparations={}
def failure(log):
 message,instruction=verifier_failure(log)
 if message.startswith('no terminating verifier diagnostic'):
  found=re.findall(r'^R\d+ tried to subtract pointer from scalar$',log,re.M)
  if found:message=found[-1]
 return message,instruction
for arm in ['before','after']:
 prep={read(p)['id']:read(p) for p in (raw/arm/'preparation').glob('*')};assert set(prep)==affected;preparations[arm]=prep;done=set()
 for archive in sorted((raw/arm/'kvm').glob('*.tar.gz')):
  with tarfile.open(archive) as t:data={m.name.removeprefix('./'):t.extractfile(m).read() for m in t if m.isfile()}
  for filename,blob in data.items():
   if not filename.endswith('.json') or not filename[:-5].isdigit():continue
   index=int(filename[:-5]);assert index not in done;done.add(index);r=json.loads(blob);log=data[filename[:-5]+'.verifier'].decode(errors='replace')
   checks=verdicts(log,bool(r['rc']),failure);named.extend(dict(arm=arm,load_id=index,raw=str(archive.relative_to(ROOT)),**c) for c in checks)
   stop=(failure(log)[0] or failure(data.get(filename[:-5]+'.libbpf',b'').decode(errors='replace'))[0]) if r['rc'] else ''
   stats=re.findall(r'processed (\d+) insns \(limit (\d+)\)',log);assert all(n=='1000000' for _,n in stats) and not r['verifier_log_full']
   loads.append(dict(arm=arm,id=index,function=prep[index]['function'],rc=r['rc'],errno=r['errno'],stage=r['stage'],slots=r['load_instructions'],functions=r['global_functions'],log_full=r['verifier_log_full'],processed=stats[-1][0] if stats else '',limit=stats[-1][1] if stats else '',cause=stop,raw=str(archive.relative_to(ROOT))))
 assert done=={i for i,r in prep.items() if not r['rc']}
initial={}
for arm in ['before','after']:
 initial[arm]={}
 for name,r in old.items():
  witness=int(r['id']) if name in typed and r['after'] in ['admitted','rejected'] else (int(witnesses[name]['after_load_id']) if name not in typed and witnesses[name]['after_load_id'] else None)
  invalidated=witness in affected
  initial[arm][name]=dict(verdict='not_checked' if invalidated else r['after'],cause='changed witness; no fresh named check' if invalidated else r['after_cause'],load_id='' if invalidated else witness if witness is not None else '',origin='fresh pending' if invalidated else 'unchanged recorded body witness or exclusion',raw='')
 for c in sorted([c for c in named if c['arm']==arm],key=lambda c:c['load_id']):
  name=c['function']
  if name not in old or old[name]['compiled']!='True':continue
  # The20 typed-entry contracts are changed only at their own diagnostic roots.
  if name in typed and c['load_id']!=int(old[name]['id']):continue
  r=initial[arm][name]
  if c['verdict']=='admitted' or (c['verdict']=='rejected' and r['verdict'] not in ['admitted','rejected']):
   r.update(verdict=c['verdict'],cause=c.get('message') or c.get('diagnostic_note',''),load_id=c['load_id'],origin='fresh named global check',raw=c['raw'])
 for name,r in initial[arm].items():
  if r['verdict']!='not_checked':continue
  prep=preparations[arm].get(int(old[name]['id']))
  if prep and prep['rc']:r['cause']=prep['cause']
  else:
   load=next((x for x in loads if x['arm']==arm and x['id']==int(old[name]['id'])),None)
   if load:r['cause']='load stopped before this body: '+load['cause']
rows=[]
for name,r in old.items():
 before=initial['before'][name];after=initial['after'][name]
 rows.append(dict(id=r['id'],function=name,kind=r['kind'],compiled=r['compiled'],proof=r['proof'],proof_cause=r['proof_cause'],recorded_before=r['after'],before=before['verdict'],after=after['verdict'],gain=after['verdict']=='admitted' and before['verdict']!='admitted',loss=after['verdict']!='admitted' and before['verdict']=='admitted',before_cause=before['cause'],after_cause=after['cause'],before_origin=before['origin'],after_origin=after['origin'],before_load_id=before['load_id'],after_load_id=after['load_id'],after_raw=after['raw']))
assert all(r['before']==r['recorded_before'] for r in rows),'fresh control differs from retained body verdict'
table('functions',rows);table('loads',loads);table('named-checks',named)
table('counts',[dict(form=label,originals=827,compiled=778,**{v:sum(r[key]==v for r in rows) for v in ['admitted','rejected','not_checked','not_compiled']},new_real_entries=0) for key,label in [('proof','retained proof control with typed entries'),('before','retained explicit checks with typed entries'),('after','explicit checks plus record-array memory selection')]])
table('changed-bodies',[r for r in rows if r['function'] in changed])
table('gains',[r for r in rows if r['gain']] or [dict(function='',gain=False)]);table('losses',[r for r in rows if r['loss']] or [dict(function='',loss=False)])
table('kinds',[dict(kind=k,originals=sum(r['kind']==k for r in rows),proof=sum(r['kind']==k and r['proof']=='admitted' for r in rows),before=sum(r['kind']==k and r['before']=='admitted' for r in rows),after=sum(r['kind']==k and r['after']=='admitted' for r in rows)) for k in sorted({r['kind'] for r in rows})])
table('sites',[dict(id=r['id'],unit=r['function'],**s) for r in shapes.values() for s in r['sites']]);table('shapes',[dict(id=r['id'],function=r['function'],checks=r['checks']) for r in shapes.values()])
table('controls',read(raw/'controls.json.gz'))
table('preparations',[dict(arm=arm,**{k:v for k,v in r.items() if k!='members'},members=len(r['members'])) for arm,prep in preparations.items() for r in prep.values()])
table('remaining-stops',[dict(verdict=v,cause=c,functions=n) for (v,c),n in collections.Counter((r['after'],r['after_cause']) for r in rows if r['after']!='admitted').most_common()])
index={(r['arm'],r['id']):r for r in loads}
table('reported-program-growth',[dict(id=i,function=next(r['function'] for r in rows if int(r['id'])==i),before_slots=index[('before',i)]['slots'],after_slots=index[('after',i)]['slots'],delta_slots=index[('after',i)]['slots']-index[('before',i)]['slots']) for i in sorted(affected) if ('before',i) in index and ('after',i) in index])
assert (raw/'before/field-authority.tsv.gz').read_bytes()==(raw/'after/field-authority.tsv.gz').read_bytes()
table('writer-summary',[dict(changed_units=len(changed),compiler_diagnostics=2*len(changed),newly_derivable_rows=len(read(raw/'writers.json.gz')),installed_rows=0)]);table('writer-delta',read(raw/'writers.json.gz') or [dict(unit='',installed=False)])
table('scope',[dict(originals=827,compiled=778,changed_units=len(changed),selected_memory_uses=sum(r['checks'] for r in shapes.values()),constant_access_copies=sum(s['cases'] for r in shapes.values() for s in r['sites']),word_checks=sum(s['word_guard'] for r in shapes.values() for s in r['sites']),affected_programs=len(affected),fresh_loads=len(loads),complete_loads=sum(not r['rc'] for r in loads),max_elf_functions=max(r['elf_functions'] for prep in preparations.values() for r in prep.values() if not r['rc']),executed_scheduler_bodies=0,timed_scheduler_calls=0,new_field_permissions=0)])
checks=[r for r in loads if r['processed']]
table('verification-scope',[dict(arm=arm,preparation_stops=sum(bool(r['rc']) for r in preparations[arm].values()),fresh_loads=sum(r['arm']==arm for r in loads),complete_loads=sum(r['arm']==arm and not r['rc'] for r in loads),instruction_stat_records=sum(r['arm']==arm and bool(r['processed']) for r in loads),maximum_processed=max(int(r['processed']) for r in checks if r['arm']==arm),limit=1000000,truncated_logs=0) for arm in ['before','after']])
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
code=[];instructions=[]
for name in sorted(changed):
 i=int(old[name]['id']);sizes={}
 for arm in ['before','after']:
  body=symbols(gzip.decompress((raw/arm/'load-objects'/(str(i)+'.o.gz')).read_bytes()))[name];sizes[arm]=len(body)//8
  for slot in range(len(body)//8):
   opcode,registers,offset,immediate=struct.unpack_from('<BBhi',body,slot*8)
   instructions.append(dict(function=name,arm=arm,slot=slot,opcode=hex(opcode),dst=registers&15,src=registers>>4,offset=offset,immediate=immediate,scope='complete ELF function before verifier/JIT; no timing'))
 code.append(dict(function=name,before_elf_bpf_slots=sizes['before'],after_elf_bpf_slots=sizes['after'],delta=sizes['after']-sizes['before'],scope='own root; ELF size is not latency'))
table('code',code)
parts=[]
for first in range(0,len(instructions),4000):
 label='instructions-'+str(first//4000);chunk=instructions[first:first+4000];table(label,chunk);parts.append(dict(file=label+'.csv',records=len(chunk),scope='complete ELF instruction records; no truncation'))
table('instructions',parts)
costs=list(csv.DictReader((HERE / '../sched-cpu-offset-checks/cost-scope.csv').open()))
for r in costs:
 if r['check']=='checked typed formal':r['source']='sched-typed-entry-checks/code.csv'
for r in costs:
 if r['source']=='cost-paired.csv':r['source']='sched-cpu-offset-checks/cost-paired.csv'
price=list(csv.DictReader((HERE/'cost-paired.csv').open()))
actual=[float(r['median_added_ns']) for r in price if r['arm']=='checked' and r['reference']=='proof']
costs.append(dict(check='101-record selection',min_added_ns=min(actual),max_added_ns=max(actual),timed_calls=1959552,extra_root_elf_bpf_slots='',source='cost-paired.csv',scope='read-only fixture; bounded variable address versus checked constant selections; not the Linux atomic body or individual-call tails'))
table('cost-scope',costs)
table('attempts',[dict(stage='initial host scope scan',failure='selector also matched28 already measured small scalar-array bodies',fix='exclude those before any KVM attempt; rebuild and rescan all778',scope='31 initial changed units retained under attempts/initial-scalar-overlap'),dict(stage='host controls',failure='none in final17 controls',fix='final-source controls rerun after narrowing',scope='host only')])
print((HERE/'counts.csv').read_text());print((HERE/'changed-bodies.csv').read_text());print((HERE/'verification-scope.csv').read_text())

# Retain composition movement and exact newly derived source-write rows.
table('rule-composition',[dict(function=r['function'],rule=n,before=json.dumps(before,sort_keys=True),after=json.dumps(after,sort_keys=True)) for r in shapes.values() if r['changed'] for n,(before,after) in enumerate(zip(r['before_rules'],r['after_rules']))])
