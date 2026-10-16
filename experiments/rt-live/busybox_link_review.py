#!/usr/bin/env python3
"""Extract scoped BusyBox arrivals, joint bindings and bounded oracle checks."""
import argparse,csv,gzip,io,json,re
from collections import Counter
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def read(path):return gzip.decompress((a.run/(path+'.gz')).read_bytes()).decode()
 def table(path):return list(csv.DictReader(io.StringIO(read(path))))
 def write(path,rows):
  assert rows
  with(a.out/path).open('w',newline='')as f:
   writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
  assert(a.out/path).stat().st_size<=1000000
 def blocks(arm):
  text=read(arm+'/workload.log');ms=list(re.finditer(r'RT_WORK_BLOCK_BEGIN (\d+) (\d+)\n(.*?)RT_WORK_BLOCK_END \1 \2 (\d+)\n',text,re.S));assert ms and all(m[4]=='0'for m in ms);return ms,text[ms[-1].end():]
 snapshots=json.loads(read('snapshots.json'));baseline={r['function']for r in snapshots[0]if r['status']=='emitted'};assert len(baseline)==140
 source={r['function']:r for r in json.loads(read('candidates.json'))};prepared=json.loads(read('prepared.json'));assert len(source)==len(prepared)==95
 links={r['function']:r for r in table('compiled/linked.csv')};new=set(links)-baseline;assert baseline<=set(links)
 oracle,_=blocks('native');body=oracle[0][3];assert all(m[3]==body for m in oracle)
 arms=[];work=[];patches=[];progress=[];journals=[];jit=[]
 for arm in ['native','compiled','failure']:
  s=json.loads(read(arm+'/summary.json'));assert int(read(arm+'/controller.rc'))==s['errors']==s['new_timing_samples']==0
  assert s['workload_ok']==(arm!='failure');arms.append(dict(arm=arm,**s))
  own={r['function']:r for r in table(arm+'/linked.csv')};pr=table(arm+'/progress.csv');progress.extend(dict(arm=arm,**r)for r in pr)
  if arm!='native':
   assert set(own)==set(links)and s['linked_in_place']==s['peak_active']==s['rolled_back']==len(links)
   assert [int(r['total_functions'])for r in pr]==[140,len(links)]
  js=table(arm+'/journal.csv');journals.extend(dict(arm=arm,**r)for r in js)
  for i in range(s['waves']):
   for step,state in [('invalid','-1'),('open','0'),('publish','1'),('update','2'),('close','-1')]:
    r=next(r for r in js if r['step']==f'wave{i}-{step}');assert r['transport_rc']=='0'and r['active_version']==state
    assert int(r['result'])<0 if step=='invalid'else r['result']=='0'
  for r in table(arm+'/entry-bytes.csv'):
   assert r['matched']=='1';v=int(r['version']);decoded=''
   if v:
    raw=int(r['word0']).to_bytes(8,'little')+int(r['word1']).to_bytes(8,'little');decoded=(int(r['trace_address'])+5+int.from_bytes(raw[1:5],'little',signed=True))%2**64
    assert raw[0]==0xe9 and decoded==int(r['target'])==int(own[r['function']]['first_target'if v==1 else'second_target'])
   patches.append(dict(arm=arm,**r,decoded_target=decoded))
  ms,tail=blocks(arm);assert all(m[3]==body for m in ms)
  final=sum(int(m[2])==len(links)for m in ms)
  if arm=='compiled':assert final and not tail
  work.append(dict(arm=arm,complete_blocks=len(ms),final_cohort_blocks=final,all_complete_bodies_equal_native=True,partial_tail_bytes=len(tail)))
  for path in sorted((a.run/arm).glob('*.exports.csv.gz')):
   prefix=path.name.removesuffix('.exports.csv.gz');name,version=prefix.rsplit('-',1);data=gzip.decompress((path.parent/(prefix+'.jit.gz')).read_bytes());root=next(r for r in table(arm+'/'+prefix+'.exports.csv')if r['function']==name)
   assert int(root['address'])==int(own[name][version+'_target'])and int(root['jit_offset'])+int(root['jit_bytes'])<=len(data)
   jit.append(dict(arm=arm,root=name,version=version,**root,total_jit_bytes=len(data)))
 for filename,rows in [('arms',arms),('workload',work),('entry-bytes',patches),('progress',progress),('journals',journals),('jit-roots',jit)]:write(filename+'.csv',rows)
 loads={r['function']:r for r in table('compiled/functions.csv')};candidates=[];reasons=[]
 for x in prepared:
  name=x['function'];row=source[name];load=loads.get(name);reason=''
  if load and(load['load_first']!='0'or load['load_second']!='0'):
   text=read('compiled/'+name+'-first.verifier');lines=text.strip().splitlines();reason=next((line for line in lines if 'replacement requires'in line or 'invalid mem access'in line or 'must be'in line or 'expects'in line),' | '.join(lines[-5:]));reason=reason or 'load rc '+load['load_first']+'; no verifier diagnostic';reasons.append(dict(function=name,stage='load',reason=reason))
  if load and load['load_first']==load['load_second']=='0'and load['cold_link']!='0':reason='cold native-entry refusal rc '+load['cold_link'];reasons.append(dict(function=name,stage='cold-link',reason=reason))
  if x['status']!='emitted':
   folder=a.run/'guarded-prepare'/str(row['id']);folder=folder if folder.exists()else a.run/'prepare'/str(row['id']);logs=sorted(folder.glob(x.get('stage','')+'.log.gz'))
   if logs:
    lines=gzip.decompress(logs[0].read_bytes()).decode(errors='replace').strip().splitlines();reason=' | '.join(lines[-3:])
   else:reason=x.get('reason','')
   selection=folder/'component/closure-selection.json.gz'
   if selection.exists():reason=json.dumps(json.loads(gzip.decompress(selection.read_bytes())))
   # Preserve the complete actual log separately; this extract is a small diagnosis.
   reasons.append(dict(function=name,stage=x.get('stage',''),reason=reason[:3500]))
  candidates.append(dict(module=row['module'],function=name,source=row['source'],source_id=row['id'],ir_sha256=row['ir_sha256'],prepared=x['status']=='emitted',preparation_stage=x.get('stage',''),load_first=load['load_first']if load else'',load_second=load['load_second']if load else'',cold_link=load['cold_link']if load else'',newly_linked=name in new,reason=reason[:3500],per_function_differential='not measured',per_call_median_ns='',per_call_tail_ns=''))
 write('candidates.csv',candidates)
 if reasons:write('refusals.csv',reasons)
 write('functions.csv',[dict(**r,newly_linked=name in new,canonical_BusyBox_member=name in source or name in baseline_busybox(a.run),execution_hits='not measured',per_function_differential='not measured',per_call_median_ns='',per_call_tail_ns='',binding_jump_instructions=1)for name,r in links.items()])
 modules=Counter(r['module']for r in links.values());old=Counter(r['module']for r in links.values()if r['function']in baseline)
 write('modules.csv',[dict(module=module,prior_linked=old[module],linked_in_place=count,newly_linked=count-old[module],active_together_peak=count,new_timing_samples=0)for module,count in sorted(modules.items())])
 bb=set(source)|baseline_busybox(a.run);write('scope.csv',[dict(prior_linked=len(baseline),linked_in_place=len(links),newly_linked=len(new),BusyBox_members_linked=len(set(links)&bb),new_source_candidates=95,emitted=sum(r['status']=='emitted'for r in prepared),newly_linked_scheduler=sum(links[x]['module']=='kernel/sched'for x in new),new_timing_samples=0,per_function_differentials='not measured')])
 write('fd-limits.csv',[dict(arm=arm,**r)for arm in ['compiled','failure']for r in table(arm+'/fd-limits.csv')])
 controls=table('undefined-controls.csv');assert len(controls)==7;write('undefined-controls.csv',controls)
 previous=json.loads(read('baseline-undefined-audit.json'));assert len(previous)==140 and not any(r['undefined']for r in previous);write('baseline-undefined-audit.csv',[dict(function=r['function'],undefined_sink_refusals=len(r['undefined']))for r in previous])
 unchanged=json.loads(read('unchanged-executables.json'));assert len(unchanged)==50 and all(r['elf_and_fields_unchanged']for r in unchanged);write('unchanged-executables.csv',unchanged)
 trial=json.loads(read('fd-limit-compiled/summary.json'));assert trial['errors']==1 and trial['linked_in_place']==trial['rolled_back']==140;write('fd-limit-trial.csv',[trial])
 fault=read('poison-compiled-serial.log');assert 'bpf_prog_c51735a41a7fe093_d_lru_del'in fault and 'RT_COMPONENT_COMPLETE'not in fault
 write('failed-execution.csv',[dict(function='d_lru_del',observed='real-entry invalid-op fault; guest incomplete',source='literal poison control in retained WK input',rollback_completed=False,per_function_state_capture='unavailable',successful_switch_credit=False)])
 print(json.dumps(dict(linked=len(links),new=len(new),modules=modules,workload=work,entry_checks=len(patches))))
def baseline_busybox(run):return {r['function']for r in csv.DictReader(io.StringIO(gzip.decompress((run/'baseline-busybox.csv.gz').read_bytes()).decode()))}
if __name__=='__main__':main()
