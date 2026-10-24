#!/usr/bin/env python3
"""Check real synchronization entries and separate-native state comparisons."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-synchronization-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='functions.json.gz';prepared=value(name);fresh={v['function']for v in prepared if v['status']=='emitted'}
assert len(prepared)==3 and fresh=={'noop_fsync','noop_direct_IO'}
for v in prepared:
 if v['function']=='simple_fsync':assert v['status']=='native'and v['reason']=='image-link: 7'
 add(v['function'],v['status'],v.get('reason','prepared_before_guest_admission'),name)
name='wave-final/13901/image-link.log.gz';assert 'unmatched source storage type 40520 file'in read(name)
add('simple_fsync_source_layout_refusal',1,'before_guest_admission;owned_file_layout_not_bound',name)
for function,count in [('noop_fsync',4),('noop_direct_IO',2)]:
 name=function+'-register-report.json.gz';report=value(name)
 assert len(report)==1 and report[0]['status']=='registers_restored'and report[0]['erased_native_arguments']==report[0]['native_arguments']==count
 assert report[0]['native_pointees_restored']==report[0]['native_probe_address_words']==0
 add(function+'_erased_unused_arguments',count,'physical_arguments_only;no_object_access_granted',name)
 name=function+'-ir.txt.gz';ir=read(name);header=next(x for x in ir.splitlines()if x.startswith('define ')and('@'+function+'(')in x)
 assert ('@'+function+'()')in header and '!ebpfos.source.value-abi'in header and '!ebpfos.source.transport-abi'in header
 nodes={m[1]:m[2]for line in ir.splitlines()if(m:=re.match(r'!(\d+) = (.*)',line))}
 record=re.search(r'!ebpfos.source.value-abi !(\d+)',header)[1];signature=re.search(r'!(\d+)',nodes[record])[1];types=re.search(r'types: !(\d+)',nodes[signature])[1]
 assert len(re.findall(r'!(\d+)',nodes[types]))==count+1
 add(function+'_original_arguments_retained',count,'source_C_signature_remains_described',name)
root='guest-checked/';old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()]
assert len(commands)==12 and all(v['errno']==0 for v in commands)
for i,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[7]['bindings']==commands[2]['bindings']
assert commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,5,8,9,10]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name)
assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
add('process_and_terminal_cases',192,'native_cases_per_execution',name)
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==128
for kind in ['ramfs','tmpfs']:
 group=[v for v in cases if v['filesystem']==kind];assert len(group)==64
 for i,v in enumerate(group):
  assert v['case']==str(i)and[v[k]for k in ['checks','errors','sync_calls','initial_size','final_size','shared_offset']]==['31','0','10','128','64','37']
 add(kind+'_synchronization_cases',64,'per_execution;31_checks;ordinary_readonly_directory_unlinked_truncated_files;payload_offset_flags_preserved;path_pipe_invalid_descriptor_refusals',name)
for workload in ['maps','console']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz')
  add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 assert actual==({'noop_fsync':2560,'noop_direct_IO':0}.get(function,771))
 add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [4,9]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid'])
  assert actual==(1280 if function=='noop_fsync'else 0)
  add('command_'+str(i)+'_'+function,actual,'actual_console_parent_entries',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name)
assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==4
add('closed_component_descriptors',4,'descriptors',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';attachments=table(name)
assert {v['function']for v in attachments}==allnames and all(v['rc']=='0'and v['version']=='1'for v in attachments)
for index,function in enumerate([v['function']for v in prepared if v['status']=='emitted'],2):
 name=root+f'compiled/session-0/candidate{2*index+1}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched
 add(function,int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs)
add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version
 add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
