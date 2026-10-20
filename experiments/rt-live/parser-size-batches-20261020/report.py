#!/usr/bin/env python3
"""Extract native policy behavior, typed calls and framework publication."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--raw',type=Path,default=Path('results/rt-parser-size-batches-20261020-01'))
p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);assert len(prepared)==2
assert {v['function']for v in prepared}=={'__control_devkmsg','__get_type_size'}
for v in prepared:
 assert v['status']=='emitted'
 add(v['function'],'emitted','preparation_status',name)
name='initial-selection-command.json.gz';assert value(name)['rc']==1 and 'StopIteration'in value(name)['stderr']
add('initial_selection','missing earlier provider metadata','host_preparation_failure',name)
name='callers-command.json.gz';calls=value(name);assert calls['rc']==0
for function,count in [('__control_devkmsg',1),('__get_type_size',2)]:
 assert sum('callq'in line and '<'+function+'>'in line for line in calls['stdout'].splitlines())==count
 add(function,count,'selected_native_direct_call_sites',name)
for run,code,reason in [('guest',16,'unterminated record'),('guest-probe',16,'unterminated record diagnosed'),('guest-lines',16,'off refuses new opens'),('guest-held-kmsg',15,'zero-length sysctl write returns EINVAL')]:
 name=run+'/native/launch.rc.gz';assert int(read(name))==code
 add(run,code,'native_fixture_exit: '+reason,name)
for run in ('guest-zero-errno','guest-iter-types'):
 root=run+'/'
 name=root+'differential.json.gz';diff=value(name);assert len(diff)==7 and all(v['equal']for v in diff)
 add(run,7,'separate_native_matching_files',name)
 name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(line)for line in read(name).splitlines()]
 assert len(commands)==12 and all(v['errno']==0 for v in commands)
 assert [len(commands[i]['active'])for i in (0,2,6,7,11)]==[2,4,0,4,0]
 assert {v['function']for v in commands[2]['functions']}=={'__control_devkmsg','__get_type_size'}
 assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
 for i in (1,3,4,5,8,9,10):assert commands[i]['children_drained']and commands[i]['differential']['equal']
 if run=='guest-iter-types':
  for i in (0,2,6,7,11):add('command_'+str(i)+'_'+commands[i]['op'],len(commands[i]['active']),'active_bindings',name)
 name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
 for function,expected in [('__control_devkmsg',1028),('__get_type_size',0 if run=='guest-zero-errno'else 48),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
  actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected,(run,function,actual)
  add(run+'_'+function,actual,'actual_published_entry_calls',name)
 if run=='guest-iter-types':
  name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
  for i,function,count in [(3,'__control_devkmsg',514),(8,'__control_devkmsg',514),(4,'__get_type_size',24),(9,'__get_type_size',24)]:
   actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual==count,(i,actual)
   add('command_'+str(i)+'_'+function,actual,'actual_workload_process_calls',name)
root='guest-iter-types/'
name=root+'native/policy.csv.gz';policy=table(name);assert len(policy)==512
for i,v in enumerate(policy):
 kind=i%8;assert int(v['case'])==i
 assert int(v['bytes'])==[3,4,10,4,5,8,4,0][kind]
 expected=([3,4,10][kind],0)if kind<3 else (-1,22)
 assert (int(v['result']),int(v['errno']))==expected
 assert int(v['mode'])==[1,2,0,0,0,0,0,0][kind]
 assert int(v['probe'])==[1,0,-2,-2,-2,-2,-2,-2][kind]
name=root+'native/widths.csv.gz';widths=table(name)
assert {(int(v['width']),int(v['index']))for v in widths}=={(width,i)for width in (8,16,32,64)for i in range(128)}
assert len(widths)==512 and all(v['result_matches']==v['wrong_type_refused']=='1'for v in widths)
for phase in ('first','restored'):
 for test in ('policy','widths'):
  name=root+'compiled/'+test+'-'+phase+'.csv.gz';assert read(name)==read(root+'native/'+test+'.csv.gz')
  add(phase+'_'+test,512,'native_matching_cases',name)
 name=root+'compiled/policy-'+phase+'.csv.gz'
 for label,count in [('accepted_policy_writes',192),('EINVAL_and_old_state_retained',320),('held_writer_and_fresh_open_checks',128)]:add(phase+'_'+label,count,'cases',name)
for arm in ('native','compiled'):
 name=root+arm+'/width-wrong.log.gz';assert 'R1 is of type task_struct but vm_area_struct is expected'in read(name)
 add(arm+'_wrong_pointer','task_struct versus vm_area_struct','verifier_argument_refusal',name)
 for width in (8,16,32,64):
  name=root+arm+'/width-'+str(width)+'.log.gz';assert "('inspect') is safe"in read(name)
  add(arm+'_return_width',width,'accepted_typed_global_result_bits',name)
 name=root+arm+'/version.gz';text=read(name).strip();assert 'Linux version 7.1.8 'in text and 'clang version 18.1.3'in text
 add(arm+'_image',text,'guest_kernel_version',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';attachments=table(name);assert len(attachments)==4 and all(v['rc']=='0'for v in attachments)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4
add('closed_component_descriptors',4,'descriptors',name)
for path in sorted((r/root/'compiled/session-0').glob('candidate*.verifier.gz')):
 text=gzip.decompress(path.read_bytes()).decode();assert 'limit 1000000'in text
 add(path.stem,1000000,'unchanged_L1_verifier_instruction_limit',str(path.relative_to(r)))
a.out.parent.mkdir(parents=True,exist_ok=True)
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
