#!/usr/bin/env python3
"""Extract publication, checked kfunc arguments and retained fixture failures."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--raw',type=Path,default=Path('results/rt-parameter-batches-20261020-01'))
p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);assert len(prepared)==2
for v in prepared:
 add(v['function'],v['status']+': '+v.get('reason',''),'preparation_status',name)
 if v['function']=='btf_param_match_suffix':assert v['status']=='emitted'
 else:assert v['function']=='btf_is_dynptr_ptr'and v['reason']=='emit: native_entry_identity'
other=Path('results/rt-subprogram-type-batches-20261020-01/prepare/functions.json.gz')
for v in json.loads(gzip.decompress(other.read_bytes())):
 expected={'bpf_find_containing_subprog':'emit: source_prototype_layout','btf_type_id_resolve':'native-entry: replacement_result_not_scalar_or_void'}
 assert v['reason']==expected[v['function']]
 rows.append((v['function'],v['reason'],'earlier_scoped_preparation_refusal',str(other)))
name='callers-command.json.gz';calls=value(name);assert calls['rc']==0
assert sum('callq'in l and '<btf_param_match_suffix>'in l for l in calls['stdout'].splitlines())==6
add('parameter_suffix',6,'selected_native_direct_call_sites',name)
for run,log,message in [
 ('guest','argument-types-1.log','expected an initialized iter_num'),
 ('guest-errno','argument-types-2.log','Unsupported reg type fp for bpf_dynptr_from_mem data'),
 ('guest-map-payload','argument-types-2.log','R4 unbounded memory access')]:
 name=run+'/native/launch.rc.gz';assert read(name).strip()=='10'
 add(run,10,'initial_native_fixture_exit',name)
 name=run+'/native/'+log+'.gz';assert message in read(name)
 add(run,message,'observed_kernel_refusal_before_final_test',name)
name='stale-comparison-run-command.json.gz';assert "compiled/names-first.csv.gz"in value(name)['stderr']
add('stale_comparison','wrong output basename','post_execution_report_failure',name)
for run in ('guest-bounded-size','guest-checked'):
 root=run+'/'
 name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(x)for x in read(name).splitlines()]
 assert len(commands)==10 and all(x['errno']==0 for x in commands)
 for i,expected in [(0,2),(2,3),(5,0),(6,3),(9,0)]:
  assert len(commands[i]['active'])==expected
  if run=='guest-checked':add('command_'+str(i)+'_'+commands[i]['op'],expected,'active_bindings',name)
 assert len(commands[2]['functions'])==1
 assert commands[2]['functions'][0]['function']=='btf_param_match_suffix'
 assert commands[2]['functions'][0]['applied']and commands[2]['functions'][0]['stage']=='current_image_verified'
 for i in (1,3,4,7,8):assert commands[i]['children_drained']and commands[i]['differential']['equal']
 name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
 for i in (3,7):
  actual=sum(int(x['calls'])for x in counts if x['function']=='btf_param_match_suffix'and int(x['pid'])==commands[i]['pid'])
  assert actual==112
  if run=='guest-checked':add('command_'+str(i),actual,'actual_workload_process_suffix_query_calls',name)
 name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
 for function,expected in [('btf_param_match_suffix',224),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
  actual=sum(int(x['calls'])for x in counts if x['function']==function);assert actual==expected
  if run=='guest-checked':add(function,actual,'actual_published_entry_calls',name)
 name=root+'native/arguments.csv.gz';cases=table(name)
 assert len(cases)==512 and {int(x['case'])for x in cases}==set(range(512))
 assert sum(x['initialization']=='-22'for x in cases)==64
 assert sum(x['initialization']=='-7'for x in cases)==64
 assert sum(int(x['slice'])>0 for x in cases)==260
 for v in cases:
  start,end,offset=int(v['start']),int(v['end']),int(v['offset']);n=end-start
  expected=-22 if n<0 else -7 if n>8388608 else 0
  assert int(v['initialization'])==expected
  assert int(v['visits'])==(n if expected==0 else 0)
  expected_sum=n*(start+end-1)//2 if expected==0 else 0
  assert int(v['sum'])==expected_sum
  assert int(v['slice'])==(8+2*offset if offset<=8 else 0)and v['refusals']=='2'
 for phase in ('first','restored'):
  name=root+'compiled/arguments-'+phase+'.csv.gz';assert read(name)==read(root+'native/arguments.csv.gz')
  if run=='guest-checked':
   add(phase,512,'native_matching_iterator_and_slice_cases',name)
   add(phase,128,'expected_invalid_or_oversized_range_returns',name)
   add(phase,260,'checked_buffer_slices',name)
   add(phase,252,'out_of_range_NULL_slices',name)
 if run=='guest-checked':
  name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(x['equal']for x in diffs)
  add('native_comparisons',5,'separate_native_matching_files',name)
  name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name)
  assert all(x['transport_rc']==x['result']=='0'for x in journal)
  closed=sum(x['step'].startswith('close-')for x in journal);assert closed==3
  add('closed_component_descriptors',3,'descriptors',name)
  for arm in ('native','compiled'):
   for variant,message in [(1,'expected an initialized iter_num'),(2,'R4 must be a known constant')]:
    name=root+arm+f'/argument-types-{variant}.log.gz';assert message in read(name)
    add(arm+'_wrong_'+str(variant),message,'verifier_argument_refusal',name)
   name=root+arm+'/version.gz';add(arm+'_image',read(name).strip(),'guest_kernel_version',name)
  for path in sorted((r/root/'compiled/session-0').glob('candidate*.verifier.gz')):
   text=gzip.decompress(path.read_bytes()).decode();assert 'limit 1000000'in text
   add(path.stem,1000000,'unchanged_L1_verifier_instruction_limit',str(path.relative_to(r)))
a.out.parent.mkdir(parents=True,exist_ok=True)
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
