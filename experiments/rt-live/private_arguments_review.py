#!/usr/bin/env python3
"""Extract private-argument code deltas and scoped real-entry KVM evidence."""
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
   writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows({k:v.rstrip()if isinstance(v,str)else v for k,v in row.items()}for row in rows)
  assert(a.out/path).stat().st_size<=1000000
 def blocks(arm):
  text=read(arm+'/workload.log');ms=list(re.finditer(r'RT_WORK_BLOCK_BEGIN (\d+) (\d+)\n(.*?)RT_WORK_BLOCK_END \1 \2 (\d+)\n',text,re.S));assert ms and all(m[4]=='0'for m in ms);return ms,text[ms[-1].end():]
 baseline=json.loads(read('baseline.json'));assert len(baseline)==181;names={x['function']for x in baseline};links={r['function']:r for r in table('compiled/linked.csv')};assert set(links)==names
 preparation=json.loads(read('preparation.json'));assert len(preparation)==181;changed={x['function']for x in preparation if x['changed']};assert len(changed)==10
 helpers=[dict(root=x['function'],**h)for x in preparation for h in x['helpers']];assert len(helpers)==17 and sum(h['arguments_before']-h['arguments_after']for h in helpers)==68 and sum(h['calls']for h in helpers)==35
 write('helpers.csv',helpers);write('preparation.csv',[dict(function=x['function'],changed=x['changed'],helpers=len(x['helpers']),fields_unchanged=x['fields_unchanged'])for x in preparation])
 oracle,_=blocks('native');body=oracle[0][3];assert all(m[3]==body for m in oracle)
 arms=[];work=[];patches=[];progress=[];journals=[];jit=[]
 for arm in ['native','compiled','failure','product-kvm/compiled','product-kvm/failure']:
  s=json.loads(read(arm+'/summary.json'));assert int(read(arm+'/controller.rc'))==s['errors']==s['new_timing_samples']==s['load_failures']==s['cold_failures']==0
  assert s['workload_ok']==not_failure(arm);arms.append(dict(arm=arm,**s));own={r['function']:r for r in table(arm+'/linked.csv')}
  if arm!='native':assert set(own)==names and s['linked_in_place']==s['peak_active']==s['rolled_back']==181 and s['waves']==1
  progress.extend(dict(arm=arm,**r)for r in table(arm+'/progress.csv'));js=table(arm+'/journal.csv');journals.extend(dict(arm=arm,**r)for r in js)
  for i in range(s['waves']):
   for step,state in [('invalid','-1'),('open','0'),('publish','1'),('update','2'),('close','-1')]:
    r=next(r for r in js if r['step']==f'wave{i}-{step}');assert r['transport_rc']=='0'and r['active_version']==state
    assert int(r['result'])<0 if step=='invalid'else r['result']=='0'
  for r in table(arm+'/entry-bytes.csv'):
   assert r['matched']=='1';v=int(r['version']);decoded=''
   if v:
    raw=int(r['word0']).to_bytes(8,'little')+int(r['word1']).to_bytes(8,'little');decoded=(int(r['trace_address'])+5+int.from_bytes(raw[1:5],'little',signed=True))%2**64;assert raw[0]==0xe9 and decoded==int(r['target'])==int(own[r['function']]['first_target'if v==1 else'second_target'])
   patches.append(dict(arm=arm,**r,decoded_target=decoded))
  ms,tail=blocks(arm);assert all(m[3]==body for m in ms);final=sum(m[2]=='181'for m in ms)
  if arm.endswith('compiled'):assert final and not tail
  work.append(dict(arm=arm,complete_blocks=len(ms),full181_cohort_blocks=final,all_complete_bodies_equal_native=True,partial_tail_bytes=len(tail)))
  for path in sorted((a.run/arm).glob('*.exports.csv.gz')):
   prefix=path.name.removesuffix('.exports.csv.gz');name,version=prefix.rsplit('-',1);data=gzip.decompress((path.parent/(prefix+'.jit.gz')).read_bytes());root=next(r for r in table(arm+'/'+prefix+'.exports.csv')if r['function']==name);assert int(root['address'])==int(own[name][version+'_target'])and int(root['jit_offset'])+int(root['jit_bytes'])<=len(data);jit.append(dict(arm=arm,root=name,version=version,**root,total_jit_bytes=len(data)))
 for filename,rows in [('arms',arms),('workload',work),('entry-bytes',patches),('progress',progress),('journals',journals),('jit-roots',jit)]:write(filename+'.csv',rows)
 write('functions.csv',[dict(**r,private_helpers_compacted=name in changed,execution_hits='not measured',per_function_differential='not measured',per_call_median_ns='',per_call_tail_ns='',binding_jump_instructions=1)for name,r in links.items()])
 modules=Counter(x['module']for x in links.values());write('modules.csv',[dict(module=module,linked_in_place=n,active_together_peak=n,new_timing_samples=0)for module,n in sorted(modules.items())])
 controls=json.loads(read('controls/summary.json'));assert controls['host_state_pairs']==4097 and controls['return_and_state_match']and len(controls['controls'])==8;write('controls.csv',controls['controls'])
 counts=json.loads(read('code/counts.json'));assert sum(x['removed_instructions']for x in counts)==140 and all(x['removed_instructions']==0 for x in counts if x['root']!=x['function']);write('code-counts.csv',counts)
 instructions=json.loads(read('code/instructions.json'));write('jit-instructions.csv',instructions);native=json.loads(read('code/native-instructions.json'));write('native-instructions.csv',native);calls=json.loads(read('code/calls.json'));write('calls.csv',calls);write('instruction-diffs.csv',json.loads(read('code/diffs.json')))
 callers=json.loads(read('code/native-callers.json'));assert len(callers)==12;write('native-callers.csv',callers)
 extra=[]
 for root in sorted(changed):
  before=Counter(x['normalized']for x in instructions if x['root']==x['function']==root and x['arm']=='before');after=Counter(x['normalized']for x in instructions if x['root']==x['function']==root and x['arm']=='after');zeroings=sum(v for k,v in(before-after).items()if k.startswith('xor '));delta=next(x for x in counts if x['root']==x['function']==root);assert zeroings==delta['removed_instructions'];extra.append(dict(function=root,native_instructions=sum(x['function']==root for x in native),**{k:v for k,v in delta.items()if k not in['root','function']},removed_scalar_zeroings=zeroings,static_native_caller_edges=sum(x['root']==root for x in callers),per_call_median_ns='',per_call_tail_ns=''))
 write('root-code.csv',extra)
 product=json.loads(read('product-controls.json'));sections=json.loads(read('product-section-controls.json'));assert len(product)==len(sections)==8 and all(x['fields_equal']and x['automatic_sibling_tool']for x in product)and all(x['code_equal']for x in sections);write('product-controls.csv',product);write('product-sections.csv',[dict(x,different_sections=';'.join(x['different_sections']),code_sections=';'.join(x['code_sections']))for x in sections])
 helper_code=json.loads(read('helper-code-controls.json'));assert len(helper_code)==17 and all(x['jit_body_bytes_unchanged']for x in helper_code);write('helper-code-controls.csv',helper_code)
 print(json.dumps(dict(linked=181,changed=10,helper_instances=17,removed_formals=68,source_helper_calls=35,removed_static_zeroings=140,workload=work,entry_checks=len(patches))))
def not_failure(arm):return not arm.endswith('failure')
if __name__=='__main__':main()
