#!/usr/bin/env python3
"""Join fresh changed-program checks with complete unchanged witnesses."""
import argparse,collections,csv,gzip,json,re,struct,subprocess,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import verdicts
from verifier_diagnostics import verifier_failure
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve()
read=lambda p:json.load(gzip.open(p,'rt'))
def table(name,rows):
 rows=list(rows);assert rows;fields=list(dict.fromkeys(k for r in rows for k in r))
 with (HERE/(name+'.csv')).open('w') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/(name+'.csv')).stat().st_size<=1_000_000
old={r['function']:r for r in csv.DictReader((HERE / '../sched-record-word-checks/functions.csv').open())};assert len(old)==827
affected=set(read(raw/'affected.json.gz')['affected']);shapes={read(p)['function']:read(p) for p in (raw/'rows').glob('*')};assert len(shapes)==778
loads=[];named=[];preparations={}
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
   stats=re.findall(r'processed (\d+) insns \(limit (\d+)\)',log)
   loads.append(dict(arm=arm,id=index,rc=r['rc'],errno=r['errno'],stage=r['stage'],slots=r['load_instructions'],functions=r['global_functions'],log_full=r['verifier_log_full'],processed=stats[-1][0] if stats else '',limit=stats[-1][1] if stats else '',cause=stop,raw=str(archive.relative_to(ROOT))))
 assert done=={i for i,r in prep.items() if not r['rc']}
initial={}
for arm in ['before','after']:
 initial[arm]={}
 for name,r in old.items():
  witness=int(r['after_load_id']) if r['after_load_id'] else None
  invalidated=witness in affected
  initial[arm][name]=dict(verdict=('not_checked' if invalidated else r['after']),cause=('old program changed; no fresh named check' if invalidated else r['after_cause']),load_id='' if invalidated else r['after_load_id'],origin='fresh pending' if invalidated else 'unchanged complete program witness' if witness is not None else 'prior unexamined or uncompiled',raw='')
 for c in sorted([c for c in named if c['arm']==arm],key=lambda c:c['load_id']):
  if c['function'] not in old or old[c['function']]['compiled']!='True':continue
  r=initial[arm][c['function']]
  if c['verdict']=='admitted' or (c['verdict']=='rejected' and r['verdict'] not in ['admitted','rejected']):
   r.update(verdict=c['verdict'],cause=c.get('message') or c.get('diagnostic_note',''),load_id=c['load_id'],origin='fresh named global check',raw=c['raw'])
 for name,r in initial[arm].items():
  if r['verdict']=='not_checked':
   prep=preparations[arm].get(int(old[name]['id']))
   if prep and prep['rc']:r['cause']=prep['cause']
   else:
    load=next((x for x in loads if x['arm']==arm and x['id']==int(old[name]['id'])),None)
    if load:r['cause']='load stopped before this body: '+load['cause']
rows=[]
for name,r in old.items():
 before=initial['before'][name];after=initial['after'][name]
 rows.append(dict(id=r['id'],function=name,kind=r['kind'],compiled=r['compiled'],proof=r['proof'],recorded_before=r['after'],before=before['verdict'],after=after['verdict'],gain=after['verdict']=='admitted' and before['verdict']!='admitted',loss=after['verdict']!='admitted' and before['verdict']=='admitted',before_cause=before['cause'],after_cause=after['cause'],before_origin=before['origin'],after_origin=after['origin'],before_load_id=before['load_id'],after_load_id=after['load_id'],after_raw=after['raw']))
assert all(r['before']==r['recorded_before'] for r in rows),'fresh before witnesses differ'
table('functions',rows);table('loads',loads)
table('counts',[dict(form=label,originals=827,compiled=sum(r['compiled']=='True' for r in rows),**{v:sum(r[key]==v for r in rows) for v in ['admitted','rejected','not_checked','not_compiled']},new_real_entries=0) for key,label in [('proof','without NULL/backedge passes'),('before','retained eight-rule composition'),('after','composition plus memory-use NULL checks')]])
table('gains',[r for r in rows if r['gain']] or [dict(function='',gain=False)]);table('losses',[r for r in rows if r['loss']] or [dict(function='',loss=False)])
table('kinds',[dict(kind=k,originals=sum(r['kind']==k for r in rows),before=sum(r['kind']==k and r['before']=='admitted' for r in rows),after=sum(r['kind']==k and r['after']=='admitted' for r in rows)) for k in sorted({r['kind'] for r in rows})])
table('sites',[dict(id=r['id'],unit=r['function'],**s) for r in shapes.values() for s in r['sites']])
table('shapes',[dict(id=r['id'],function=r['function'],checks=r['checks'],) for r in shapes.values()])
table('controls',read(raw/'controls.json.gz'))
table('preparations',[dict(arm=arm,**{k:v for k,v in r.items() if k!='members'},members=len(r['members'])) for arm,prep in preparations.items() for r in prep.values()])
table('remaining-stops',[dict(verdict=v,cause=c,functions=n) for (v,c),n in collections.Counter((r['after'],r['after_cause']) for r in rows if r['after']!='admitted').most_common()])
table('changed-bodies',[r for r in rows if r['function'] in read(raw/'affected.json.gz')['changed']])
index={(r['arm'],r['id']):r for r in loads}
table('reported-program-growth',[dict(id=i,function=next(r['function'] for r in rows if int(r['id'])==i),before_slots=index[('before',i)]['slots'],after_slots=index[('after',i)]['slots'],delta_slots=index[('after',i)]['slots']-index[('before',i)]['slots']) for i in sorted(affected) if ('before',i) in index and ('after',i) in index])
table('scope',[dict(originals=827,units_scanned=778,changed_units=sum(r['changed'] for r in shapes.values()),total_prototype_null_checks=sum(r['checks'] for r in shapes.values()),stored_value_sites=sum(s['kind']=='stored pointer value' for r in shapes.values() for s in r['sites']),decoded_atomic_sites=sum(s['kind']=='decoded atomic memory operand' for r in shapes.values() for s in r['sites']),literal_null_conflicts=sum(len(r['literal_null_conflicts']) for r in shapes.values()),affected_programs=len(affected),fresh_loads=len(loads),complete_loads=sum(r['rc']==0 for r in loads),max_elf_functions=max(r['elf_functions'] for prep in preparations.values() for r in prep.values() if not r['rc']))])
table('cost-scope',[dict(form='memory-use NULL checks',timed_calls=0,source='this experiment',scope='admission and ELF size; no new source execution or timing'),dict(form='check fixtures',timed_calls='',source='prior-check-costs.csv',scope='prior isolated medians; cannot add them into full-body cost')])
(raw/'named-evidence.json.gz').write_bytes(gzip.compress(json.dumps(named).encode()))
print('admitted proof/before/after',*[sum(r[k]=='admitted' for r in rows) for k in ['proof','before','after']]);print('gains/losses',sum(r['gain'] for r in rows),sum(r['loss'] for r in rows))

def symbols(blob):
 assert blob[:6]==b'\x7fELF\x02\x01'
 offset=struct.unpack_from('<Q',blob,40)[0];size,count=struct.unpack_from('<HH',blob,58)
 sections=[struct.unpack_from('<IIQQQQIIQQ',blob,offset+n*size) for n in range(count)]
 result=[]
 for section in sections:
  if section[1]!=2:continue
  strings=sections[section[6]];names=blob[strings[4]:strings[4]+strings[5]]
  for pos in range(section[4],section[4]+section[5],section[9]):
   name,info,other,defined,address,length=struct.unpack_from('<IBBHQQ',blob,pos)
   if info&15==2 and defined:
    assert length%8==0;result.append((names[name:].split(b'\0',1)[0].decode(),length//8))
 return result
code=[]
for arm,prep in preparations.items():
 for i,r in prep.items():
  if r['rc']:continue
  for function,slots in symbols(gzip.decompress((raw/arm/'load-objects'/(str(i)+'.o.gz')).read_bytes())):
   if function in shapes and shapes[function]['changed']:code.append(dict(arm=arm,load_id=i,function=function,elf_bpf_slots=slots,scope='function ELF slots before verifier expansion; no timing'))
table('code',code)



previous=list(csv.DictReader((HERE / '../../performance/sched-record-word-cost/prior-check-costs.csv').open()))
table('prior-check-costs',previous)
root_names={int(r['id']):r['function'] for r in rows}
by_code={(r['arm'],r['function']):r['elf_bpf_slots'] for r in code if root_names[r['load_id']]==r['function']}
table('code-deltas',[dict(function=name,before_elf_slots=by_code[('before',name)],after_elf_slots=by_code[('after',name)],delta_slots=by_code[('after',name)]-by_code[('before',name)],scope='own root ELF; no JIT or timing') for name in sorted(read(raw/'affected.json.gz')['changed']) if ('before',name) in by_code and ('after',name) in by_code])
checks=[r for r in loads if r['processed']]
assert all(r['limit']=='1000000' for r in checks) and not any(r['log_full'] for r in loads)
table('verification-scope',[dict(arm=arm,preparation_stops=sum(bool(r['rc']) for r in preparations[arm].values()),fresh_loads=sum(r['arm']==arm for r in loads),complete_loads=sum(r['arm']==arm and not r['rc'] for r in loads),instruction_stat_records=sum(r['arm']==arm and bool(r['processed']) for r in loads),maximum_processed=max(int(r['processed']) for r in checks if r['arm']==arm),limit=1000000,truncated_logs=0) for arm in ['before','after']])
assert (raw/'before/field-authority.tsv.gz').read_bytes()==(raw/'after/field-authority.tsv.gz').read_bytes()
table('authority',[dict(function=l.split('\t')[0],btf_id=l.split('\t')[1],offset=l.split('\t')[2],size=l.split('\t')[3],origin='same prior compiler-derived per-CPU rows; no new grants') for l in read(raw/'authority/delta.json.gz')['added']])
writer_delta=read(raw/'writers.json.gz')
table('writer-summary',[dict(changed_units=sum(r['changed'] for r in shapes.values()),compiler_invocations=2*sum(r['changed'] for r in shapes.values()),newly_derivable_rows=len(writer_delta),installed_rows=0)])
table('attempts',[dict(stage='plugin build',failure='one auto declaration mixed Instruction and Function pointer deductions',fix='separate declarations',verifier_effect='none; compiler stopped'),dict(stage='operation audit build',failure='Module was incomplete without its own header',fix='include llvm/IR/Module.h explicitly',verifier_effect='none; host compilation stopped'),dict(stage='repeat host control',failure='equal metadata attachments listed in another order on fresh parse',fix='compare every attachment/value after sorting attachment order',verifier_effect='none; no source instruction change')])
assembly=[];audit=raw/'work/assembly';audit.mkdir(exist_ok=True)
for arm in ['before','after']:
 for index in [3805,4331]:
  name=root_names[index];obj=audit/(arm+'-'+str(index)+'.o');obj.write_bytes(gzip.decompress((raw/arm/'load-objects'/(str(index)+'.o.gz')).read_bytes()))
  output=subprocess.check_output(['llvm-objdump-18','-dr',obj],text=True);(raw/(arm+'-'+str(index)+'-disassembly.gz')).write_bytes(gzip.compress(output.encode(),mtime=0))
  active=False
  for line in output.splitlines():
   if re.match(r'^[0-9a-f]+ <'+name+'>:',line):active=True;continue
   if active and line.startswith('Disassembly of section'):break
   m=re.match(r'\s*(\d+):\s*((?:[0-9a-f]{2}\s+)+)\s*(\S.*)$',line)
   if active and m:
    offset,encoded,instruction=m.groups();assembly.append(dict(arm=arm,function=name,slot=int(offset),bytes=''.join(encoded.split()),instruction=instruction,scope='ELF BPF before verification; no JIT claim'))
  assert any(r['arm']==arm and r['function']==name for r in assembly)
table('instructions',assembly)
table('operation-preservation',read(raw/'operation-preservation.json.gz'))

# Deliberately NULL native calls are not turned into always-taken errors.
null_callers=['setup_proxy_exec','sched_cpu_dying','setup_sched_thermal_decay_shift','dequeue_task_idle','__sched_clock_work']
assert all(shapes[n]['checks']==0 for n in null_callers)
table('deliberate-null-callers',[dict(function=n,new_guards=shapes[n]['checks'],before=initial['before'][n]['verdict'],after=initial['after'][n]['verdict'],before_cause=initial['before'][n]['cause'],after_cause=initial['after'][n]['cause'],scope='original NULL call retained; no trap substitution') for n in null_callers])
