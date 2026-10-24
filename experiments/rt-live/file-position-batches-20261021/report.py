#!/usr/bin/env python3
"""Read file-position/write-validation admission and preserve refused source members."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-file-position-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
prepared=value('functions.json.gz');fresh={'generic_atomic_write_valid'};attempted=fresh|{'generic_write_checks_count'};old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=fresh|old
refusals={'no_seek_end_llseek':'emit: missing_compiled_dependency','generic_file_llseek_size':'emit: logical_argument_layout','generic_file_llseek':'emit: missing_compiled_dependency','fixed_size_llseek':'emit: missing_compiled_dependency','default_llseek':'emit: logical_argument_layout'};load_refusals={'generic_write_checks_count':'generic_write_check_limits'}
assert len(prepared)==7 and {v['function']for v in prepared if v['status']=='emitted'}==attempted
for v in prepared:
 if v['function']in refusals:assert v['reason']==refusals[v['function']]
 add(v['function'],v['status'],v.get('reason','prepared_for_guest_admission'),'functions.json.gz')
root='guest-checked/';check_plan(value(root+'plan.json.gz'),r/'guest-checked')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==attempted|set(refusals)and commands[2]['partial']is True
for function in fresh:
 v=outcomes[function];assert v['applied']is True and v['errno']==0 and v['stage']=='current_image_verified'
for function,reason in refusals.items():
 v=outcomes[function];assert v['stage']=='catalog'and v['errno']==-2 and not v['applied']and v['preparation_reason']==reason
for function in load_refusals:
 v=outcomes[function];assert v['stage']=='program_load'and v['errno']==-13 and not v['applied']and v['reason']=='not_verified_current_image'
 add(function+'_admission_refusal',-13,'program_load;unavailable_external_function_'+load_refusals[function],name)
add('new_verified_exports',1,'independent_components;resident_credential_bindings_preserved',name)
for index in [1,3,4,5,8,9,10]:assert commands[index]['children_drained']is True and commands[index]['differential']['equal']is True
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):
 assert v['case']==str(index)and[v[k]for k in ['checks','errors','bytes','mode','linked','unlinked','fault_errno','missing_errno','closed_errno','position']]==['73','0','64','640','2','0','14','2','9','7']
 assert v['xattr_errno']=='95'and v['fifo_bytes']=='64'and v['extended_bytes']=='8192'and v['tail_zero']=='1'and v['statx_size']=='64'and v['statx_mode']=='640'and v['statx_links']=='1'and v['seek_checks']=='20'and v['shared_seek']=='22'and v['seek_errno']=='22'and v['eof_read']=='0'
 assert int(v['checksum'])==sum((index*13+j*7)&255 for j in range(64))
add('ordinary_inode_cases',64,'per_execution;73_checks;20_seek_checks;dup_shares_file_position;pread_preserves_offset;negative_SET_and_END_preserve_offset;seek_past_EOF_reads_zero_bytes;FIFO_operations_and_unlinked_FIFO_handle;unsupported_xattr_preserves_buffer;8192_byte_extension_zero_tail_and_retruncate;hard_link_and_symlink;rename;chmod;shared_inode_link_counts;unlinked_open_file;guard_page_EFAULT_preserves_position_and_bytes;ENOENT_and_EBADF',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,len(table(name)),'separate_native_matching_cases',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 add('process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 if function in old:assert actual==771
 if function=='generic_atomic_write_valid':assert actual==0
 add(function+'_actual_calls',actual,'all_observed_compiled_entry_calls;zero_is_publication_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';pid_counts=table(name)
for index in [4,9]:
 pid=commands[index]['pid']
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in pid_counts if v['function']==function and v['pid']==str(pid)and v['tgid']==str(pid))
  add('command_'+str(index)+'_'+function+'_calls',actual,'actual_parent_entry_calls;includes_workload_output',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==3
add('closed_component_descriptors',3,'descriptors',name)
for function in sorted(attempted):
 matches=[]
 for path in (r/root/'compiled/session-0').glob('candidate*.verifier.gz'):
  text=gzip.decompress(path.read_bytes()).decode()
  if "('"+function+"')"in text or 'Validating '+function+'()'in text:matches.append((path,text))
 assert len(matches)==1;path,text=matches[0];matched=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert matched
 if function in fresh:assert "('"+function+"') is safe for any args that match its prototype"in text
 else:assert 'calling kernel function '+load_refusals[function]+' is not allowed'in text
 add(function+'_verifier',int(matched[1]),'processed_instructions;'+('admitted'if function in fresh else'refused_unavailable_external_function')+';unchanged_L1_1000000_limit',str(path.relative_to(r)))
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
relocated=value('generated-client-relocations.json.gz');assert len(relocated)==8 and sum(v['bytes']for v in relocated)==57622184
add('generated_controller_relocation_bytes',57622184,'eight_completed_build_clients_moved_to_var_tmp_with_paths_and_contents_preserved;raw_and_canonical_artifacts_untouched','generated-client-relocations.json.gz')
add('kvm_boots',2,'one_native_and_one_compiled_boot',root+'differential.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
