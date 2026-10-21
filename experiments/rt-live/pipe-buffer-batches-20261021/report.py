#!/usr/bin/env python3
"""Check pipe-buffer publication and data/sparse-page differentials."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-buffer-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
for prefix,count in [('',5),('final/',9)]:
 name=prefix+'functions.json.gz'
 if not(r/name).exists()and not prefix:continue
 prepared=value(name);assert len(prepared)==count
 for v in prepared:add(v['function'],v['status'],v.get('reason','prepared_not_yet_admitted'),name)
name='final/functions.json.gz';prepared=value(name);fresh={v['function']for v in prepared if v['status']=='emitted'};assert fresh=={'generic_pipe_buf_get','zero_pipe_buf_release','zero_pipe_buf_try_steal','zero_pipe_buf_get','anon_pipe_buf_try_steal'}
refused=[v for v in prepared if v['status']!='emitted'];assert {v['function']for v in refused}=={'generic_pipe_buf_release','generic_pipe_buf_try_steal','splice_grow_spd','splice_shrink_spd'}
for v in refused:
 assert v['reason']=='emit: missing_compiled_dependency'
 dependencies={d['callee']for f in v['diagnostic']['refused']for d in f['dependencies']};add(v['function'],','.join(sorted(dependencies)),'missing_compiled_bodies;no_admission_credit',name)
eligible=fresh;fresh={'zero_pipe_buf_release','zero_pipe_buf_try_steal','zero_pipe_buf_get'};failed=eligible-fresh
old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
initial='guest-checked/';initial_present=(r/(initial+'compiled/session-0/commands.jsonl.gz')).exists()
if initial_present:
 name='initial-run-command.json.gz';receipt=value(name);assert receipt['rc']==1 and 'named transition failed'in receipt['stderr'];add('initial_all_five_request',1,'original_expected_success_plan_failed;raw_failure_preserved',name)
 name=initial+'compiled/session-0/commands.jsonl.gz';before=[json.loads(v)for v in read(name).splitlines()];assert len(before)==12 and before[2]['errno']==-125 and all(not v['applied']for v in before[2]['functions'])
 assert before[2]['bindings']==before[0]['bindings']and set(before[2]['active'])==old and before[7]['bindings']==before[0]['bindings']and not before[11]['active']
 add('initial_atomic_refusal_preserves_bindings',2,'prior_UID_bindings',name)
 for v in before[2]['functions']:add('initial_'+v['function'],v['errno'],v['stage']+';not_published',name)
 for native,compiled in [('maps.csv','maps-first.csv'),('maps.csv','maps-restored.csv'),('pipes.csv','pipes-first.csv'),('pipes.csv','pipes-restored.csv'),('credentials.txt','credentials-before.txt'),('credentials.txt','credentials-after.txt'),('credentials.txt','credentials-restored.txt')]:
  assert read(initial+'native/'+native+'.gz')==read(initial+'compiled/'+compiled+'.gz')
 add('initial_native_comparisons',7,'captured_separate_native_files;original_host_validation_failed_at_atomic_refusal',initial+'compiled/pipes-first.csv.gz')
root='guest-final/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==13 and commands[3]['errno']==-125 and all(v['errno']==0 for i,v in enumerate(commands)if i!=3)
for i,wanted in [(0,old),(2,allnames),(3,allnames),(7,set()),(8,allnames),(12,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[8]['bindings']==commands[3]['bindings']==commands[2]['bindings']
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
assert {v['function']for v in commands[3]['functions']if v['errno']==-13}==failed
assert all(not v['applied']for v in commands[3]['functions'])
for v in commands[3]['functions']:add(v['function'],v['errno'],v['stage']+';atomic_refusal_keeps_prior_bindings',root+'compiled/session-0/commands.jsonl.gz')
for i in [1,4,5,6,9,10,11]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64;add('process_and_terminal_cases',192,'native_cases_per_execution',name)
name=root+'native/pipes.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):assert v==dict(case=str(i),checks='54',errors='0',duplicated_words='8',moved_words='8',hole_words='16',file_offset='97',file_size='12288')
add('pipe_buffer_transfer_cases',64,'per_execution;tee_preserves_source;splice_moves_bytes;hole_duplicates_read_zero;explicit_offsets_preserve_file_position_and_size;five_descriptors_closed',name)
for workload in ['maps','pipes']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz');add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==({'__x64_sys_getuid':771,'__x64_sys_geteuid':771,'zero_pipe_buf_release':256,'zero_pipe_buf_get':128,'zero_pipe_buf_try_steal':0}[function]);add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==5;add('closed_component_descriptors',5,'descriptors',name)
for index,function,expected in [(5,'zero_pipe_buf_release',8),(7,'zero_pipe_buf_try_steal',9),(9,'zero_pipe_buf_get',9)]:
 name=root+f'compiled/session-0/candidate{index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched and int(matched[1])==expected;add(function,expected,'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
for index,function,register in [(11,'generic_pipe_buf_get','R6'),(12,'anon_pipe_buf_try_steal','R1')]:
 name=root+f'compiled/session-0/candidate{index}.verifier.gz';text=read(name);assert register+" invalid mem access 'scalar'"in text and '@ atomic.h:23'in text and '+52)'in text;add(function,-13,'program_load_refusal;tagged_page_head_scalar_before_refcount_load;no_admission_credit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',4 if initial_present else 2,'one_native_one_compiled_per_attempt;initial_atomic_refusal_retained',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
