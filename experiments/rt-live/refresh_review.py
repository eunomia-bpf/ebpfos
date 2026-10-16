#!/usr/bin/env python3
"""Extract the retained WK scheduler delta and its on-demand KVM bindings."""
import argparse,csv,gzip,io,json,re
from collections import Counter
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def read(name):return gzip.decompress((a.run/(name+'.gz')).read_bytes()).decode()
 def rows(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,data):
  assert data
  with(a.out/name).open('w',newline='')as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
  assert(a.out/name).stat().st_size<=1000000
 manifest=json.loads(read('manifest.json'));prepared=json.loads(read('prepare/functions.json'));source={x['function']:x for x in manifest};assert len(source)==len(prepared)==123
 loads=rows('growth-compiled/functions.csv');links={x['function']:x for x in rows('growth-compiled/linked.csv')};old={x['function']for x in rows('baseline-linked.csv')}
 candidates=[]
 for x in prepared:
  identity=source[x['function']];details=[]
  if x.get('stage')=='image-link':details.append(read('prepare/'+str(identity['id'])+'/image-link.log').split('\n',1)[-1].strip())
  elif x.get('stage')=='native-boundary':details.append(read('prepare/'+str(identity['id'])+'/native-boundary.log').split('\n')[1])
  elif x.get('stage')=='emit':
   f=a.run/'metadata'/str(identity['id'])/'component/abi-selection-0.json.gz'
   if f.exists():details.extend(y['status']for y in json.loads(gzip.decompress(f.read_bytes()))['functions'])
   f=a.run/'metadata'/str(identity['id'])/'component/entry-sites.json.gz'
   if f.exists():details.extend(y['status']for y in json.loads(gzip.decompress(f.read_bytes()))['entries'])
  actual=[y for y in loads if y['function']==x['function']]
  candidates.append(dict(module='kernel/sched',function=x['function'],source_id=identity['id'],source_ir_sha256=identity['ir_sha256'],emitted=x['status']=='emitted',preparation_stage=x.get('stage',''),preparation_reason=x.get('reason',''),detail='; '.join(details),already_linked=x['function']in old,linked_in_place=x['function']in links,last_first_load_rc=actual[-1]['load_first']if actual else'',last_second_load_rc=actual[-1]['load_second']if actual else'',last_cold_link_rc=actual[-1]['cold_link']if actual and actual[-1]['load_first']==actual[-1]['load_second']=='0'else''))
 write('candidates.csv',candidates);write('preparation-counts.csv',[dict(stage=s or'emitted',count=n)for s,n in Counter(x.get('stage')for x in prepared).items()])
 write('functions.csv',[dict(**x,newly_linked=x['function']not in old,per_function_differential='not measured',per_call_median_ns='',per_call_tail_ns='',entry_jump_instructions=1)for x in links.values()])
 def blocks(label):
  t=read(label+'/workload.log');ms=list(re.finditer(r'RT_WORK_BLOCK_BEGIN (\d+) (\d+)\n(.*?)RT_WORK_BLOCK_END \1 \2 (\d+)\n',t,re.S));assert ms and all(m[4]=='0'for m in ms);return ms,t[ms[-1].end():]
 native,_=blocks('growth-native');body=native[0][3];arms=[];patches=[];journals=[];progress=[];work=[];exports=[]
 for label in ['growth-native','growth-compiled','growth-failure']:
  summary=json.loads(read(label+'/summary.json'));assert int(read(label+'/controller.rc'))==0 and summary['errors']==summary['new_timing_samples']==0;assert summary['workload_ok']==(label!='growth-failure');arms.append(dict(arm=label,**summary))
  ms,tail=blocks(label);assert all(m[3]==body for m in ms)
  if label=='growth-compiled':assert not tail and any(int(m[2])==len(links)for m in ms)
  work.append(dict(arm=label,complete_blocks=len(ms),all_complete_bodies_equal_native=True,final_cohort_blocks=sum(int(m[2])==len(links)for m in ms),partial_tail_bytes=len(tail)))
  js=rows(label+'/journal.csv');journals.extend(dict(arm=label,**x)for x in js)
  pr=rows(label+'/progress.csv');progress.extend(dict(arm=label,**x)for x in pr)
  ownlinks={x['function']:x for x in rows(label+'/linked.csv')}
  if label!='growth-native':assert summary['linked_in_place']==summary['peak_active']==summary['rolled_back']==len(links) and set(ownlinks)==set(links)and int(pr[0]['total_functions'])==135 and int(pr[-1]['total_functions'])==len(links)
  for i in range(summary['waves']):
   for step,state in [('invalid','-1'),('open','0'),('publish','1'),('update','2'),('close','-1')]:
    x=next(y for y in js if y['step']==f'wave{i}-{step}');assert x['transport_rc']=='0'and x['active_version']==state
    if step=='invalid':assert int(x['result'])<0 and x['descriptor']=='-1'
    else:assert x['result']=='0'
  for x in rows(label+'/entry-bytes.csv'):
   assert x['matched']=='1';v=int(x['version']);decoded=''
   if v:
    code=int(x['word0']).to_bytes(8,'little')+int(x['word1']).to_bytes(8,'little');decoded=(int(x['trace_address'])+5+int.from_bytes(code[1:5],'little',signed=True))%2**64
    assert code[0]==0xe9 and decoded==int(x['target'])==int(ownlinks[x['function']]['first_target'if v==1 else'second_target'])
   patches.append(dict(arm=label,**x,decoded_target=decoded))
  for f in(a.run/label).glob('*.exports.csv.gz'):
   prefix=f.name.removesuffix('.exports.csv.gz');name,version=prefix.rsplit('-',1);jit=gzip.decompress((f.parent/(prefix+'.jit.gz')).read_bytes());record=next(x for x in rows(label+'/'+prefix+'.exports.csv')if x['function']==name)
   assert int(record['jit_offset'])+int(record['jit_bytes'])<=len(jit)and int(record['address'])==int(ownlinks[name][version+'_target']);exports.append(dict(arm=label,root=name,version=version,**record,total_jit_bytes=len(jit)))
 write('arms.csv',arms);write('entry-bytes.csv',patches);write('journals.csv',journals);write('progress.csv',progress);write('workload.csv',work);write('jit-roots.csv',exports)
 write('modules.csv',[dict(module='kernel/sched',prior_linked=135,linked_in_place=len(links),newly_linked=len(set(links)-old),active_together_peak=len(links),candidate_sources=123,emitted_candidates=sum(x['status']=='emitted'for x in prepared),new_timing_samples=0)])
 c=json.loads(read('fields-check/check.json'));iso=json.loads(read('field-isolation/check.json'));assert c['rc']==c['malformed_snapshots']==0 and c['snapshot_sizes']==[0,1,2]and iso['old_global_rc']!=0 and iso['new_producer_rc']==0 and iso['executable_and_field_table_unchanged']
 writer=json.loads(read('writer-positive/check.json'));assert writer['rc']==0 and writer['field_rows']==4 and writer['executable_and_field_table_unchanged'] and len(read('writer-positive/source-fields.tsv').splitlines())-1==3
 write('field-controls.csv',[dict(control='ordinary source rows',emitted=2,refused=0,unchanged_sections_and_field_tables=2,retained_writer_rows=''),dict(control='one invalid owning row',emitted=1,refused=1,unchanged_sections_and_field_tables=1,retained_writer_rows=''),dict(control='calc_global_load_tick writer',emitted=1,refused=0,unchanged_sections_and_field_tables=1,retained_writer_rows=3)])
 print(json.dumps(dict(linked=len(links),new=sorted(set(links)-old),checks=len(patches),arms=arms,workload=work)))
if __name__=='__main__':main()
