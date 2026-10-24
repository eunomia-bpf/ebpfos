#!/usr/bin/env python3
"""Check filesystem exports and an internal string member."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-filesystem-operations-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='functions.json.gz';prepared=value(name);fresh={v['function']for v in prepared if v['status']=='emitted'};assert len(prepared)==5 and fresh=={'simple_xattr_space','simple_statfs'}
for v in prepared:
 if v['function']=='vfs_setpos':assert v['status']=='native'and v['reason']=='image-link: 7'
 if v['function']=='simple_open':assert v['status']=='native'and v['reason']=='emit: source_prototype_layout'
 if v['function']=='strlen':assert v['status']=='compiled'and 'site'not in v
 add(v['function'],v['status'],v.get('reason','internal_member_without_native_entry'if v['status']=='compiled'else 'prepared_before_guest_admission'),name)
name='wave-final/12818/image-link.log.gz';assert 'unmatched source storage type 40520 file'in read(name);add('vfs_setpos_storage',40520,'source_file_layout_does_not_match_L1;before_guest_loading',name)
if (r/'initial-functions.json.gz').exists():
 name='initial-functions.json.gz';initial=value(name);assert len(initial)==4 and {v['function']for v in initial if v['status']=='emitted'}=={'simple_statfs'};add('initial_scope',3,'pre_guest_preparation_refusals',name)
name='member-bodies/functions.json.gz';members=value(name);assert len(members)==1 and members[0]['function']=='strlen'and members[0]['status']=='compiled';add('strlen_member',1,'compiled_internal_subprogram;no_native_entry',name)
name='wave-1/13849/component/provider-imports-0-0.log.gz';assert 'compiled_import strlen'in read(name);add('xattr_member_import',1,'C++_compiled_import;closure_reverified_with_caller',name)
name='xattr-component-disassembly.txt.gz';assembly=read(name);assert '<strlen>:'in assembly and re.search(r'R_BPF_64_32\s+strlen',assembly);add('direct_member_call',1,'ELF_BPF_call_relocation_to_strlen',name)
if (r/'initial-disk-prepare-command.json.gz').exists():
 name='initial-disk-prepare-command.json.gz';failed=value(name);assert failed['rc']==1 and 'No space left on device'in failed['stderr'];add('initial_host_prepare',1,'disk_exhaustion_before_any_guest_launch;not_a_verifier_result',name)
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
 assert v['case']==str(i)and v['checks']=='20'and v['errors']=='0'and [v[k]for k in ['type','block_size','name_limit','blocks','files','size','hole_bytes','read_bytes']]==['2240043254','4096','255','0','0','136','64','64']
add('ramfs_cases',64,'per_execution;path_and_descriptor_statfs;file_offsets;sparse_zero_hole;hard_links;held_inode_after_unlink;mount_removed',name)
for workload in ['maps','console']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz');add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 if function in old:assert actual==771
 if function=='simple_statfs':assert actual==384
 elif function in fresh:assert actual==0
 add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [4,9]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid'])
  if function=='simple_statfs':assert actual==192
  else:assert actual==0
  add('command_'+str(i)+'_'+function,actual,'actual_console_parent_entries',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4;add('closed_component_descriptors',4,'descriptors',name)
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
