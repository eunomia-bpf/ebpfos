import gzip,json,re,csv,sys,hashlib,shutil
from pathlib import Path
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-step-packets-20261014';R=ROOT/'results/u-step-packets-20261014';OUT=ROOT/'experiments/u-imports/step-local-packets-20261014';sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import verdicts
from run import verifier_failure
remaining={'hash','htab_map_hash','btf_ctx_arg_idx','trace_probe_compare_arg_type','trace_probe_match_command_args'};rows=[]
for x in json.load(gzip.open(R/'objects.json.gz','rt')):
 n=x['function']
 for arm in ['before','after']:
  p=next(R.glob('stats-*-'+n+'-'+arm+'.json.gz'));m=json.load(gzip.open(p,'rt'));v=gzip.open(p.with_name(p.name.replace('.json.gz','.verifier.gz')),'rt').read();o='admitted' if m['rc']==0 else 'not_checked'
  if n in remaining and arm=='after':
   verbose=gzip.open(next(R.glob('verbose-*-'+n+'-after.verifier.gz')),'rt').read();own=next((z for z in verdicts(verbose,True,verifier_failure) if z['function']==n),None);o=own['verdict'] if own else 'not_checked'
  match=re.search(r'processed (\d+) insns',v)
  rows.append(dict(kind='remaining_regression' if n in remaining else 'preserved_control',function=n,arm=arm,rc=m['rc'],own_body=o,failure=verifier_failure(v)[0] if m['rc'] else '',processed=match.group(1) if match else '',case='',detail='',object_sha256=hashlib.sha256((B/n/(arm+'.o')).read_bytes()).hexdigest(),authority_sha256=hashlib.sha256((B/n/(arm+'.fields')).read_bytes()).hexdigest()))
a=[x.strip() for x in gzip.open(R/'fixture-after-records.gz','rt') if x.startswith('RESULT,')];n=[x.strip() for x in gzip.open(R/'fixture-native-records.gz','rt') if x.startswith('RESULT,')];assert a==n and len(a)==2048
for case,line in enumerate(a):
 rows.append(dict(kind='native_differential',function='packet_loop',arm='after/native',rc=0,own_body='executed',failure='',processed='',case=case,detail=line,object_sha256='',authority_sha256=''))
for line in gzip.open(R/'controls-final.gz','rt'):
 if not line.strip():continue
 rows.append(dict(kind='host_control',function='step_local_packet',arm='after',rc=0,own_body='',failure='',processed='',case=line.split()[0].removeprefix('case='),detail=line.strip(),object_sha256='',authority_sha256=''))
for arm in ['before','after','native']:
 rc=gzip.open(R/('fixture-'+arm+'-rc.gz'),'rt').read().strip();v=gzip.open(R/('fixture-'+arm+'-verifier.log.gz'),'rt').read() if arm!='native' else ''
 rows.append(dict(kind='fixture',function='step_packet_entry',arm=arm,rc=rc,own_body='executed' if rc=='0' else 'not_executed',failure=verifier_failure(v)[0] if rc!='0' else '',processed='',case='',detail='2048 records' if rc=='0' else '0 executions',object_sha256='',authority_sha256=''))
with (OUT/'data.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
assert (OUT/'data.csv').stat().st_size<1000000
for n in ['rebuild.py','prepare.py','scope.py','verbose.py','fixture.py','report.py']:
 shutil.copyfile(B/n,OUT/n);(R/(n+'.gz')).write_bytes(gzip.compress((B/n).read_bytes()))
for n in ['prefix_local_storage.h','returning_loop_steps.h','bounded_loop_callbacks.h','test_step_local_packets.cpp']:
 (R/(n+'.gz')).write_bytes(gzip.compress((ROOT/'tools/componentizer/idioms'/n).read_bytes()))
(R/'callback-controls-final.log.gz').write_bytes(gzip.compress((B/'callback-controls-final.log').read_bytes()))
print('rows',len(rows),'bytes',(OUT/'data.csv').stat().st_size,'new own',sum(x['own_body']=='admitted' for x in rows if x['kind']=='remaining_regression' and x['arm']=='after'))
