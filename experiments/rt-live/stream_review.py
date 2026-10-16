#!/usr/bin/env python3
"""Extract incremental-link evidence without inventing per-function timings."""
import argparse,csv,gzip,io,json,re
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
 def blocks(label):
  text=read(label+'/workload.log');pattern=r'RT_WORK_BLOCK_BEGIN (\d+) (\d+)\n(.*?)RT_WORK_BLOCK_END \1 \2 (\d+)\n'
  found=list(re.finditer(pattern,text,re.S));assert found
  for m in found:assert m[4]=='0'
  return found,text[found[-1].end():]
 oracle,tail=blocks('full-native');assert not tail;body=oracle[0][3];assert all(m[3]==body for m in oracle)
 arms=[];progress=[];patches=[];journals=[];work=[];extents=[]
 for label in ['trial-compiled','full-native','processed-compiled','processed-failure']:
  s=json.loads(read(label+'/summary.json'));assert int(read(label+'/controller.rc'))==0 and s['errors']==0
  assert s['new_timing_samples']==0
  assert s['workload_ok']==(label!='processed-failure')
  arms.append(dict(arm=label,**s))
  js=rows(label+'/journal.csv');journals.extend(dict(arm=label,**x)for x in js)
  pr=rows(label+'/progress.csv');progress.extend(dict(arm=label,**x)for x in pr)
  ps=rows(label+'/entry-bytes.csv');links={x['function']:x for x in rows(label+'/linked.csv')}
  if label.startswith('processed'):
   assert [int(x['total_functions'])for x in pr]==[64,125,135]
   assert s['linked_in_place']==s['peak_active']==s['rolled_back']==135 and s['waves']==3 and s['load_failures']==3 and s['cold_failures']==0
  for ordinal in range(s['waves']):
   for step,state in [('invalid','-1'),('open','0'),('publish','1'),('update','2'),('close','-1')]:
    j=next(x for x in js if x['step']==f'wave{ordinal}-{step}')
    assert j['transport_rc']=='0'and j['active_version']==state
    if step=='invalid':assert int(j['result'])<0 and j['descriptor']=='-1'
    else:assert j['result']=='0'
  for x in ps:
   assert x['matched']=='1';v=int(x['version']);name=x['function'];link=links[name]
   raw=int(x['word0']).to_bytes(8,'little')+int(x['word1']).to_bytes(8,'little')
   decoded=''
   if v:
    decoded=(int(x['trace_address'])+5+int.from_bytes(raw[1:5],'little',signed=True))%2**64
    assert raw[0]==0xe9 and decoded==int(x['target'])==int(link['first_target'if v==1 else'second_target'])
   patches.append(dict(arm=label,**x,decoded_target=decoded))
  ms,remaining=blocks(label);assert all(m[3]==body for m in ms)
  if label=='processed-compiled':assert any(m[2]=='135'for m in ms)and not remaining
  work.append(dict(arm=label,complete_blocks=len(ms),final_cohort_blocks=sum(m[2]=='135'for m in ms),all_complete_bodies_equal_native=True,partial_tail_bytes=len(remaining)))
  for path in sorted((a.run/label).glob('*.exports.csv.gz')):
   prefix=path.name.removesuffix('.exports.csv.gz');jit=gzip.decompress((path.parent/(prefix+'.jit.gz')).read_bytes());exports=rows(label+'/'+prefix+'.exports.csv')
   for x in exports:assert int(x['jit_offset'])+int(x['jit_bytes'])<=len(jit)
   name,version=prefix.rsplit('-',1);selected=next(x for x in exports if x['function']==name)
   assert int(selected['address'])==int(links[name][version+'_target'])
   extents.append(dict(arm=label,root=name,version=version,**selected,total_jit_bytes=len(jit)))
 write('arms.csv',arms);write('progress.csv',progress);write('entry-bytes.csv',patches);write('journals.csv',journals);write('workload.csv',work);write('jit-roots.csv',extents)
 loads=rows('processed-compiled/functions.csv');linked={x['function']:x for x in rows('processed-compiled/linked.csv')};write('functions.csv',[dict(module=x['module'],function=x['function'],load_first=x['load_first'],load_second=x['load_second'],cold_link=x['cold_link']if x['load_first']==x['load_second']=='0'else'',linked_in_place=x['function']in linked,per_function_differential='not measured',per_call_median_ns='',per_call_tail_ns='',entry_jump_instructions=1 if x['function']in linked else'')for x in loads])
 write('modules.csv',[dict(module='kernel/sched',source_artifacts=234,emitted=138,linked_in_place=135,active_together_peak=135,waves=3,load_refused=3,new_timing_samples=0)])
 c=json.loads(read('producer-check/check.json'));assert c['rc']==c['malformed_snapshots']==0 and c['snapshot_sizes']==[0,1,2]and len(c['executable_and_field_tables_unchanged'])==2
 write('producer.csv',[dict(snapshots=','.join(map(str,c['snapshot_sizes'])),observations=c['observations'],malformed_snapshots=0,completion_count=c['final_size'],unchanged_executable_sections_and_field_tables=2)])
 print(json.dumps(dict(arms=arms,entry_checks=len(patches),workload=work)))
if __name__=='__main__':main()
