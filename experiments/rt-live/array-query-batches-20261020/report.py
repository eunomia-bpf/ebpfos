#!/usr/bin/env python3
"""Extract publication, cleanup and denied-execution evidence separately."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--raw',type=Path,default=Path('results/rt-array-query-batches-20261020-01'))
p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
a=p.parse_args();r=a.raw;rows=[]
def read(name,root=r):return gzip.decompress((root/name).read_bytes()).decode()
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(io.StringIO(read(name))))
def add(check,result,unit,name,root=r):rows.append((check,result,unit,str(root/name)))
strings=Path('results/rt-string-query-batches-20261020-01')
for v in json.loads(read('prepare/functions.json.gz',strings)):
    assert v['reason']=='native-entry: no_entry_trace_site'
    add(v['function'],v['reason'],'refusal_before_publication','prepare/functions.json.gz',strings)
prepared=value('cleanup/prepare/functions.json.gz');assert len(prepared)==5
for v in prepared:
    add(v['function'],v['status']+': '+v.get('reason',''),'preparation_status','cleanup/prepare/functions.json.gz')
    if v['function']in {'btf_nr_types','btf_named_start_id'}:assert v['status']=='emitted'
    else:assert v['status']=='native'
for i in [8371,8373]:
    name=f'prepare/{i}/component/storage-{i}.log.gz'
    assert 'source layout mismatch' in read(name) and 'dummy_bpf_prog' in read(name)
    add('program_array_'+str(i),'dummy_bpf_prog source layout mismatch','refusal_before_verification',name)
name='guest/native/launch.rc.gz';assert read(name).strip()=='16'
add('initial_native_fixture',16,'native_launch_rc_before_publication',name)
name='guest/native-serial.log.gz';assert 'query 3: -2/-22/-22/-22 expected 61615'in read(name)
add('initial_native_lookup','ENOENT versus userspace type ID 61615','native_helper_and_libbpf_disagree',name)
name='guest-final/compiled/session-0/candidate5.verifier.gz'
assert 'terminal effect would lead to reference leak'in read(name)
assert all(f'Unreleased reference id={i}'in read(name)for i in (2,3,4))
add('initial_named_query',3,'unreleased_iterators_before_terminal',name)
name='guest-final/compiled/session-0/commands.jsonl.gz';failed=[json.loads(x)for x in read(name).splitlines()]
assert failed[2]['errno']==-125 and len(failed[2]['active'])==2
assert {x['function']for x in failed[2]['functions']}=={'btf_nr_types','btf_named_start_id'}
assert all(not x['applied'] for x in failed[2]['functions'])
add('refused_batch_preserves_earlier_bindings',2,'active_bindings',name)
name='cleanup-before-command.json.gz';control=value(name);assert control['rc']==3 and 'lifetime-marked wrong liveness'in control['stderr']
add('lifetime_control_before',3,'host_control_rc',name)
name='cleanup-controls-command.json.gz';control=value(name);assert control['rc']==0 and 'COMPLETED,14,errors,0'in control['stdout']
assert all(x in control['stdout']for x in ('escaped,known=0','dynamic-cell,known=0','joined-conditional,known=0'))
add('cleanup_controls_after',14,'host_controls_passed',name)
for arm,releases,unresolved in [('prepare',0,2),('cleanup/prepare',3,0)]:
    name=arm+'/9604/component/null-uses-0.log.gz';text=read(name);data=json.loads(text.split('\n',1)[1])
    q=next(v for v in data['functions']if v['function']=='btf_named_start_id')
    assert q['iterator_failure_releases']==releases and q['unresolved_iterator_failures']==unresolved
    add(arm+'_named_cleanup',releases,'generated_iterator_releases',name)
name='btf-order-command.json.gz';data=value(name);assert data['rc']==0 and 'descending_name_pairs,14,,'in data['stdout']
add('frozen_image_name_order',14,'descending_adjacent_BTF_names',name)
root='guest-fixed/'
for arm in ['native','compiled']:
    name=root+arm+'/version.gz';identity=read(name).strip()
    assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity
    add(arm+'_verifier_image',identity,'guest_kernel_version',name)
name='compiler-command.json.gz';assert value(name)['rc']==0
add('compiler',value(name)['stdout'].splitlines()[0],'host_compiler_version',name)
for path in sorted((r/root/'compiled/session-0').glob('candidate*.verifier.gz')):
    text=gzip.decompress(path.read_bytes()).decode()
    for function in ['btf_nr_types','btf_named_start_id']:
        if "('"+function+"') is safe"in text:
            limit=re.search(r'limit (\d+)',text);assert limit and limit[1]=='1000000'
            add(function,limit[1],'unchanged_L1_verifier_instruction_limit',str(path.relative_to(r)))
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(x)for x in read(name).splitlines()]
assert len(commands)==10 and all(x['errno']==0 for x in commands)
assert [len(commands[i]['active'])for i in (0,2,5,6,9)]==[2,4,0,4,0]
assert all(x['applied'] and x['stage']=='current_image_verified'for x in commands[2]['functions'])
for i in (0,2,5,6,9):add('command_'+str(i)+'_'+commands[i]['op'],len(commands[i]['active']),'active_bindings',name)
add('new_names_published',2,'functions',name)
for i in (1,3,4,7,8):assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(x['equal']for x in diffs)
add('separate_native_boot_differentials',5,'matching_files',name)
name=root+'native/queries.csv.gz';data=table(name);lookup=[x for x in data if x['operation']=='lookup'];layouts=[x for x in data if x['operation']=='layout']
assert len(lookup)==512 and len(layouts)==32
assert sum(x['result']!=x['userspace_id']for x in lookup)==64
add('native_helper_metadata_disagreements',64,'of_512_lookup_cases_preserved',name)
for phase in ('first','restored'):
    name=root+'compiled/'+phase+'.csv.gz';assert read(name)==read(root+'native/queries.csv.gz')
    add(phase,512,'native_matching_lookup_controls',name)
    add(phase,1536,'expected_EINVAL_helper_refusals',name)
    add(phase,32,'typed_map_extent_data_and_metadata_controls',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
for function,expected in [('btf_nr_types',0),('btf_named_start_id',0),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
    calls=sum(int(x['calls'])for x in counts if x['function']==function);assert calls==expected
    add(function,calls,'observed_published_entry_calls',name)
name='native-callers-command.json.gz';data=value(name);assert data['rc']==0 and data['callers']==[]
add('out_of_line_native_query_callers',0,'direct_call_or_jump_sites_in_image',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name)
assert all(x['transport_rc']==x['result']=='0'for x in journal)
assert len([x for x in journal if x['step'].startswith('close-')])==4
add('closed_component_descriptors',4,'descriptors',name)
for name in ['body-first-join-command.json.gz','body-opaque-join-command.json.gz','body-full-definition-join-command.json.gz','body-address-join-command.json.gz']:
    data=value(name);assert data['rc']==1
    add(name.removesuffix('-command.json.gz'),data['stderr'].strip(),'source_join_refusal',name)
name='body-join-command.json.gz';assert value(name)['rc']==0
add('type_count_body_source_join',0,'host_join_rc',name)
for arm in ['guest-body','guest-body-observed']:
    name=arm+'/native/body.csv.gz';assert len(table(name))==1024
    add(arm,1024,'native_only_body_inputs',name)
    name=arm+'/compiled/session-0/commands.jsonl.gz';replies=[json.loads(x)for x in read(name).splitlines()]
    for index in (4,9):assert replies[index]['wait_status']==14*256 and not replies[index]['differential']['equal']
    add(arm,0,'compiled_body_executions',name)
name='guest-body-observed/compiled/session-0/stderr.gz';assert read(name).count('body case 0 rc -1 errno 1 retval 0')==2
add('body_test_run',1,'EPERM_before_invocation',name)
a.out.parent.mkdir(parents=True,exist_ok=True)
with a.out.open('w')as f:
    writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
