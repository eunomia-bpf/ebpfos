#!/usr/bin/env python3
"""Check scalar null-device callbacks and shared iterator and pipe state."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-null-scalar-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='functions.json.gz';prepared=value(name);fresh={v['function']for v in prepared if v['status']=='emitted'};assert len(prepared)==7 and fresh=={'pipe_to_null','read_iter_null','uring_cmd_null','write_null','read_null'}
reasons={'null_lseek':'image-link: 7','write_iter_null':'emit: missing_compiled_dependency'}
for v in prepared:
 if v['function']in reasons:assert v['status']=='native'and v['reason']==reasons[v['function']]
 if v['function']=='write_iter_null':assert v['diagnostic']['refused'][0]['dependencies'][0]['callee']=='iov_iter_advance';add('write_iter_null_dependency','iov_iter_advance','missing_compiled_body;not_published',name)
 add(v['function'],v['status'],v.get('reason','prepared_before_guest_admission'),name)
name='wave-final/18362/image-link.log.gz';assert 'unmatched source storage type 40520 file'in read(name);add('null_lseek_storage',40520,'source_file_layout_does_not_match_L1;before_guest_loading',name)
root='guest-checked/';old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for i,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[7]['bindings']==commands[2]['bindings']
assert commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,5,8,9,10]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64;add('process_and_terminal_cases',192,'native_cases_per_execution',name)
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):
 assert v['case']==str(i)and v['checks']=='42'and v['errors']=='0'and [v[k]for k in ['readv','writev','ignored_readv','ignored_writev','splice_prefix','splice_tail','zero_splice','empty_errno','eof','scalar_read','scalar_write','pread','pwrite','ignored_read','ignored_write']]==['0','32','0','16','17','15','16','11','0','0','32','0','32','0','16']
add('null_device_cases',64,'per_execution;42_checks;scalar_positioned_vectored_EOF_and_writes;NULL_zero_length_and_protected_buffers;protected_unused_buffers_untouched;null_and_zero_splice_consumption;EAGAIN_and_EOF;device_seeks_return_zero',name)
for workload in ['maps','console']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz');add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 if function in old:assert actual==771
 if function in {'pipe_to_null','read_iter_null','read_null','write_null'}:assert actual=={'pipe_to_null':384,'read_iter_null':256,'read_null':768,'write_null':1024}[function]
 elif function in fresh:assert actual==0
 add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
add('actual_new_callback_calls',2432,'scalar_1792_pipe_384_iterator_256;uring_callback_admitted_but_not_called',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [4,9]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid'])
  if function in {'pipe_to_null','read_iter_null','read_null','write_null'}:assert actual=={'pipe_to_null':192,'read_iter_null':128,'read_null':384,'write_null':512}[function]
  else:assert actual==0
  add('command_'+str(i)+'_'+function,actual,'actual_console_parent_entries',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==7;add('closed_component_descriptors',7,'descriptors',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';attachments=table(name);assert {v['function']for v in attachments}==allnames and all(v['rc']=='0'and v['version']=='1'for v in attachments)
for index,function in enumerate([v['function']for v in prepared if v['status']=='emitted'],2):
 name=root+f'compiled/session-0/candidate{2*index+1}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched;add(function,int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
