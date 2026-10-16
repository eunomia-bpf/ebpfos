#!/usr/bin/env python3
"""Extract checked register restoration, real linking and explicit unknown costs."""
import argparse,csv,gzip,io,json,re
from collections import Counter
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def read(name):return gzip.decompress((a.run/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,data):
  assert data
  with(a.out/name).open('w',newline='')as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
  assert(a.out/name).stat().st_size<=1000000
 manifest=json.loads(read('manifest.json'));assert len(manifest)==47;source={x['function']:x for x in manifest};prepared=json.loads(read('prepare-02/functions.json'));links={x['function']:x for x in table('register-compiled/linked.csv')};loads=table('register-compiled/functions.csv');newloads={x['function']:x for x in loads[-9:]};assert len(links)==140 and len(newloads)==9
 candidates=[];restored=0
 for x in prepared:
  item=source[x['function']];base='metadata/second/'+str(item['id'])+'/component/';report=json.loads(read(base+'register-report-0.json'))[0];restored+=report['status']=='registers_restored';sites=a.run/(base+'entry-sites.json.gz');refused=json.loads(gzip.decompress(sites.read_bytes()))['refused']if sites.exists()else[];load=newloads.get(x['function']);reason=''
  if load and load['load_first']!='0':
   reason=read('register-compiled/'+x['function']+'-first.verifier').split('replacement requires a scalar or void result')[0];assert 'replacement requires a scalar or void result'in read('register-compiled/'+x['function']+'-first.verifier');reason='replacement requires a scalar or void result (before instruction verification)'
  candidates.append(dict(module='kernel/sched',function=x['function'],source_id=item['id'],register_status=report['status'],native_arguments=report.get('native_arguments',''),private_packet_readers_inlined=report.get('private_packet_readers_inlined',''),emitted=x['status']=='emitted',entry_refusal=';'.join(y['status']for y in refused),load_first=load['load_first']if load else'',load_second=load['load_second']if load else'',load_reason=reason,newly_linked=x['function']in links,per_function_differential='not measured',per_call_median_ns='',per_call_tail_ns=''))
 assert restored==43 and sum(x['emitted']for x in candidates)==9 and sum(x['newly_linked']for x in candidates)==1
 write('candidates.csv',candidates);write('register-counts.csv',[dict(status=s,count=n)for s,n in Counter(x['register_status']for x in candidates).items()])
 write('functions.csv',[dict(**x,newly_linked=x['function']in newloads,per_function_differential='not measured',per_call_median_ns='',per_call_tail_ns='',binding_jump_instructions=1)for x in links.values()])
 def blocks(label):
  text=read(label+'/workload.log');matches=list(re.finditer(r'RT_WORK_BLOCK_BEGIN (\d+) (\d+)\n(.*?)RT_WORK_BLOCK_END \1 \2 (\d+)\n',text,re.S));assert matches and all(m[4]=='0'for m in matches);return matches,text[matches[-1].end():]
 native,_=blocks('register-native');body=native[0][3];arms=[];progress=[];patches=[];journals=[];work=[];jit=[]
 for label in ['register-native','register-compiled','register-failure','optimized-compiled','optimized-failure']:
  summary=json.loads(read(label+'/summary.json'));assert int(read(label+'/controller.rc'))==0 and summary['errors']==summary['new_timing_samples']==0
  assert summary['workload_ok']==not_failure(label);arms.append(dict(arm=label,withdrawn_diagnostic=label.startswith('optimized'),**summary))
  own={x['function']:x for x in table(label+'/linked.csv')};pr=table(label+'/progress.csv');progress.extend(dict(arm=label,**x)for x in pr)
  if label.startswith('register-')and label!='register-native':assert summary['linked_in_place']==summary['peak_active']==summary['rolled_back']==140 and [int(x['total_functions'])for x in pr]==[139,140]and set(own)==set(links)
  if label.startswith('optimized'):assert summary['linked_in_place']==summary['peak_active']==summary['rolled_back']==139 and summary['load_failures']==13
  js=table(label+'/journal.csv');journals.extend(dict(arm=label,**x)for x in js)
  for i in range(summary['waves']):
   for step,state in [('invalid','-1'),('open','0'),('publish','1'),('update','2'),('close','-1')]:
    row=next(x for x in js if x['step']==f'wave{i}-{step}');assert row['transport_rc']=='0'and row['active_version']==state
    if step=='invalid':assert int(row['result'])<0 and row['descriptor']=='-1'
    else:assert row['result']=='0'
  for x in table(label+'/entry-bytes.csv'):
   assert x['matched']=='1';v=int(x['version']);decoded=''
   if v:
    raw=int(x['word0']).to_bytes(8,'little')+int(x['word1']).to_bytes(8,'little');decoded=(int(x['trace_address'])+5+int.from_bytes(raw[1:5],'little',signed=True))%2**64;assert raw[0]==0xe9 and decoded==int(x['target'])==int(own[x['function']]['first_target'if v==1 else'second_target'])
   patches.append(dict(arm=label,**x,decoded_target=decoded))
  matches,tail=blocks(label);assert all(m[3]==body for m in matches)
  if label=='register-compiled':assert not tail and any(m[2]=='140'for m in matches)
  work.append(dict(arm=label,complete_blocks=len(matches),all_complete_bodies_equal_native=True,final_140_cohort_blocks=sum(m[2]=='140'for m in matches),partial_tail_bytes=len(tail)))
  if label.startswith('optimized'):continue
  for f in(a.run/label).glob('*.exports.csv.gz'):
   prefix=f.name.removesuffix('.exports.csv.gz');name,version=prefix.rsplit('-',1);data=gzip.decompress((f.parent/(prefix+'.jit.gz')).read_bytes());root=next(x for x in table(label+'/'+prefix+'.exports.csv')if x['function']==name);assert int(root['address'])==int(own[name][version+'_target'])and int(root['jit_offset'])+int(root['jit_bytes'])<=len(data);jit.append(dict(arm=label,root=name,version=version,**root,total_jit_bytes=len(data)))
 write('arms.csv',arms);write('progress.csv',progress);write('entry-bytes.csv',patches);write('journals.csv',journals);write('workload.csv',work);write('jit-roots.csv',jit)
 members=table('busybox-members.csv');assert len(members)==8 and all(x['function']in links for x in members);write('busybox-members.csv',members)
 write('modules.csv',[dict(module='kernel/sched',prior_linked=139,linked_in_place=140,active_together_peak=140,logic=98,probe_stubs=42,new_candidates=47,registers_restored=43,emitted=9,newly_loaded_linked=1,pointer_result_interface_refusals=8,canonical_BusyBox_members_linked=8,execution_hits_measured=0,new_timing_samples=0)])
 controls=json.loads(read('controls/summary.json'));assert controls['host_state_pairs']==4386 and controls['return_and_state_match']and len(controls['controls'])==9;write('host-controls.csv',controls['controls'])
 common=json.loads((a.run/'link-control/layouts-final/summary.json').read_bytes());assert common['controls']==96 and common['host_pairs']==8738 and common['failures']==0;write('shared-parser-controls.csv',[dict(controls=96,host_pairs=8738,failures=0,kvm=False)])
 for name in ['final-object-controls','installed-object-controls','product-controls']:
  controls=json.loads(read(name+'.json'));assert len(controls)==9
  for x in controls:assert x.get('full_elf_equal',x.get('complete_elf_unchanged',False))and x.get('fields_equal',x.get('field_table_unchanged',False))
  write(name+'.csv',controls)
 instructions=json.loads(read('code/instructions.json'));assert sum(x['function']=='group_balance_cpu'for x in instructions)==37;write('jit-instructions.csv',instructions);native=json.loads(read('code/native-instructions.json'));assert len(native)==10;write('native-instructions.csv',native);calls=json.loads(read('code/calls.json'));assert len(calls)==2;write('code-calls.csv',calls)
 caller=json.loads(read('code/native-callers.json'));assert not caller['confirmed_direct_callers'];write('native-callers.csv',[dict(function='group_balance_cpu',confirmed_direct_native_callers=0,indirect_or_address_taken='not established',inlined_copies_replaced=False,runtime_hits='not measured')])
 failed_load=next(x for x in table('optimized-compiled/functions.csv')if x['function']=='group_balance_cpu');assert failed_load['load_first']==failed_load['load_second']=='-13'
 failure=read('optimized-compiled/group_balance_cpu-first.verifier');assert "R1 invalid mem access 'scalar'"in failure
 write('withdrawn-optimization.csv',[dict(function='group_balance_cpu',change='inline actual-object scalar read helpers',cold_load_rc=int(failed_load['load_first']),raw_failure="R1 invalid mem access 'scalar'",status='withdrawn; checked helper calls retained',new_kernel_or_verifier_changes=False)])
 print(json.dumps(dict(linked=140,new='group_balance_cpu',workload=work,entry_checks=len(patches),primary_entry_checks=sum(x['arm'].startswith('register-')for x in patches))))
def not_failure(label):return not label.endswith('-failure')
if __name__=='__main__':main()
