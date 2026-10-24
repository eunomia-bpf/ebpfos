#!/usr/bin/env python3
"""Check file attribute translator publication and calls before backend refusal."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-file-attribute-source-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'fileattr_fill_xflags','fileattr_fill_flags'};missing={'fileattr_to_file_attr','shmem_fileattr_get'};refused=missing|{'copy_fsxattr_to_user'};old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=fresh|old
prepared=value('functions.json.gz');assert len(prepared)==5 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
for v in prepared:
 if v['function']in missing:assert v['reason']=='no native archive definition'
 elif v['function']=='copy_fsxattr_to_user':assert "extern '_copy_to_user'"in v['reason']
 add(v['function'],v['status'],v.get('reason','original_C_prepared_for_named_admission'),'functions.json.gz')
root='guest-current/';check_plan(value(root+'plan.json.gz'),r/'guest-current')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==fresh|refused and commands[2]['partial']is True
for function in fresh:
 v=outcomes[function];assert v['applied']is True and v['errno']==0 and v['stage']=='current_image_verified'
for function in missing:
 v=outcomes[function];assert not v['applied']and v['errno']==-2 and v['stage']=='native_entry'and v['reason']=='missing_native_entry'
v=outcomes['copy_fsxattr_to_user'];assert not v['applied']and v['errno']==-2 and v['stage']=='catalog'and v['reason']=='not_verified_current_image'
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):
 flags=(64 if index&1 else 0)|(128 if index&2 else 0);xflags=(128 if index&1 else 0)|(64 if index&2 else 0)
 assert v['case']==str(index)and[v[k]for k in ['checks','errors','requested_flags','requested_xflags','get_errno','set_errno','get_inaccessible_errno','set_fault','bytes','unlinked']]==['23','0',str(flags),str(xflags),'25','25','25','14','1','0']
add('attribute_ioctl_cases',64,'per_execution;23_checks;requested_flag_combinations;ENOTTY_from_disabled_backend;read_only_and_inaccessible_user_buffers;setter_EFAULT;duplicate_fds;unlinked_open_file_bytes;translated_fields_not_exposed',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,len(table(name)),'separate_native_matching_cases',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 add('process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);wanted=771 if function in old else 256 if function=='fileattr_fill_flags'else 128;assert actual==wanted
 add(function+'_actual_calls',actual,'observed_compiled_entry_calls;translator_execution_precedes_backend_refusal;no_field_value_readback',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';pid_counts=table(name)
for index in [4,9]:
 pid=commands[index]['pid']
 for function,wanted in [('fileattr_fill_flags',128),('fileattr_fill_xflags',64)]:
  actual=sum(int(v['calls'])for v in pid_counts if v['function']==function and v['pid']==v['tgid']==str(pid));assert actual==wanted
  add('command_'+str(index)+'_'+function,actual,'actual_console_entries',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==4
add('closed_component_descriptors',4,'descriptors',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
for function in sorted(fresh):
 matches=[]
 for path in(r/root/'compiled/session-0').glob('candidate*.verifier.gz'):
  export=path.with_name(path.name.replace('.verifier.gz','.exports.csv.gz'));exported=list(csv.DictReader(gzip.decompress(export.read_bytes()).decode().splitlines()))if export.exists()else[]
  if any(v['function']==function for v in exported):matches.append((path,exported))
 assert len(matches)==1;path,exported=matches[0];text=gzip.decompress(path.read_bytes()).decode();matched=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert matched and int(matched[1])>0
 loads=list(csv.DictReader(gzip.decompress(path.with_name(path.name.replace('.verifier.gz','.load-attempts.csv.gz')).read_bytes()).decode().splitlines()))
 assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0 and any(v['function']==function and int(v['btf_id'])>0 for v in exported)
 add(function+'_named_verifier',int(matched[1]),'processed_instructions;admitted;unchanged_L1_1000000_limit',str(path.relative_to(r)))
assert value('pipeline/summary.json.gz')==dict(selected=5,compiled=3,admitted=2)
source=value('pipeline/verified.json.gz');assert len(source)==5 and {v['function']for v in source if v['verdict'].get('admitted')}==fresh
for v in source:
 verdict=v['verdict']
 if v['function']in fresh:
  assert verdict['load_verification']=='admitted'and verdict['own_body_verdict']=='admitted';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert matched
  add(v['function']+'_source_verifier',int(matched[1]),'processed_instructions;original_configured_C;admitted','pipeline/verified.json.gz')
 else:add(v['function']+'_source_stop',0,'not_admitted;missing_source_entry_or_unresolved_user_copy','pipeline/verified.json.gz')
selection=value('pipeline/source-selection.json.gz');assert len(selection)==5 and {Path(v['source_c']).name for v in selection if 'source_c'in v}=={'file_attr.c'}
serials=list(r.rglob('*.serial.gz'));assert len(serials)==1
for path in serials:
 text=gzip.decompress(path.read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in text and 'Linux (none) 7.1.8 #6 'in text
 add('source_verification_boot',1,'all_recorded_verification_guests',str(path.relative_to(r)))
config=value('tmpfs-attribute-config.json.gz');assert config['lines']==['# CONFIG_TMPFS_XATTR is not set']
add('tmpfs_attribute_backend',0,'build_configuration_disabled;ioctl_backend_refusals_match_guest_observation','tmpfs-attribute-config.json.gz')
add('new_published_exports',2,'two_original_C_translators;resident_UID_bindings_preserved','functions.json.gz')
add('all_recorded_kvm_boots',len(serials)+2,'all_verification_guests_plus_separate_native_compiled_pair','pipeline/verify/kvm/named-source-list.serial.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
