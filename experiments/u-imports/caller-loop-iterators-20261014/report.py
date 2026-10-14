import gzip,json,re,csv,sys,hashlib,shutil
from pathlib import Path
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-caller-iterators-20261014';R=ROOT/'results/u-caller-iterators-20261014';OUT=ROOT/'experiments/u-imports/caller-loop-iterators-20261014';sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import verdicts
from run import verifier_failure
remaining={'hash','htab_map_hash','btf_ctx_arg_idx','trace_probe_compare_arg_type','trace_probe_match_command_args'};rows=[]
previous={(x['function'],x['arm']):x for x in csv.DictReader(open(ROOT/'experiments/u-imports/step-local-packets-20261014/data.csv')) if x['kind']=='remaining_regression'}
def append(**kw):
 d=dict(kind='',function='',arm='',rc='',own_body='',failure='',processed='',case='',detail='',object_sha256='',authority_sha256='');d.update(kw);rows.append(d)
for x in json.load(gzip.open(R/'objects.json.gz','rt')):
 n=x['function']
 for arm in ['before','after']:
  p=next(R.glob('stats-*-'+n+'-'+arm+'.json.gz'));m=json.load(gzip.open(p,'rt'));v=gzip.open(p.with_name(p.name.replace('.json.gz','.verifier.gz')),'rt').read();o='admitted' if m['rc']==0 else 'not_checked'
  if n in remaining and arm=='before':o=previous[n,'after']['own_body']
  if n in remaining and arm=='after':
   verbose=gzip.open(next(R.glob('verbose-*-'+n+'-after*.verifier.gz')),'rt').read();own=next((z for z in verdicts(verbose,True,verifier_failure) if z['function']==n),None);o=own['verdict'] if own else 'not_checked'
  match=re.search(r'processed (\d+) insns',v,re.I)
  append(kind='remaining_regression' if n in remaining else 'preserved_control',function=n,arm=arm,rc=m['rc'],own_body=o,failure=verifier_failure(v)[0] if m['rc'] else '',processed=match.group(1) if match else '',object_sha256=hashlib.sha256((B/n/(arm+'.o')).read_bytes()).hexdigest(),authority_sha256=hashlib.sha256((B/n/(arm+'.fields')).read_bytes()).hexdigest(),detail='Before named-body fact from byte-identical previous candidate' if arm=='before' and n in remaining and m['rc'] else '')
for x in json.load(gzip.open(R/'compiler-regressions.json.gz','rt')):
 for arm,a in x['arms'].items():append(kind='compiler_crash_regression',function=x['function'],arm=arm,rc=a['rc'],own_body='not_measured',failure='' if a['compiled'] else 'LLVM crash in iterator exit splitting',detail='compiled' if a['compiled'] else 'compiler crash; no KVM load',object_sha256=hashlib.sha256((B/'compiler-regressions'/x['function']/(arm+'.o')).read_bytes()).hexdigest() if a['compiled'] else '')
for x in json.load(gzip.open(R/'allocator-objects.json.gz','rt')):
 n=x['function']
 for arm in ['before','after']:
  p=next(R.glob('allocators-*-'+n+'-'+arm+'.json.gz'));m=json.load(gzip.open(p,'rt'));v=gzip.open(p.with_name(p.name.replace('.json.gz','.verifier.gz')),'rt').read();match=re.search(r'processed (\d+) insns',v)
  append(kind='older_allocator_control',function=n,arm=arm,rc=m['rc'],failure=verifier_failure(v)[0] if m['rc'] else '',processed=match.group(1) if match else '',detail='Retained older source prefix; not current real-caller closure credit',object_sha256=hashlib.sha256((B/n/(arm+'.o')).read_bytes()).hexdigest(),authority_sha256=hashlib.sha256((B/n/(arm+'.fields')).read_bytes()).hexdigest())
a=[x.strip() for x in gzip.open(R/'fixture-after-records.gz','rt') if x.startswith('RESULT,')];n=[x.strip() for x in gzip.open(R/'fixture-native-records.gz','rt') if x.startswith('RESULT,')];assert a==n and len(a)==2048
for case,line in enumerate(a):append(kind='native_differential',function='nested_packet_loop',arm='after/native',rc=0,own_body='executed',case=case,detail=line)
for line in gzip.open(R/'source-controls-final.gz','rt'):
 if not line.strip():continue
 append(kind='host_control',function='source_loop_iterators',arm='after',rc=0,case=line.split()[0],detail=line.strip())
for control in ['test_finite_memory_loop_iterators','test_sequential_loop_iterators']:
 for line in gzip.open(R/(control+'-controls.gz'),'rt'):
  if re.match(r'[^,]+,\d*[-]?\d*,[01]$',line.strip()):append(kind='host_control',function=control,arm='after',rc=0,case=line.split(',')[0],detail=line.strip())
for arm in ['before','after','native']:
 rc=gzip.open(R/('fixture-'+arm+'-rc.gz'),'rt').read().strip();v=gzip.open(R/('fixture-'+arm+'-verifier.log.gz'),'rt').read() if arm!='native' else ''
 append(kind='fixture',function='nested_packet_entry',arm=arm,rc=rc,own_body='executed' if rc=='0' else 'not_executed',failure=verifier_failure(v)[0] if rc!='0' else '',detail='2048 complete records' if rc=='0' else '0 executions')
with (OUT/'data.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
assert (OUT/'data.csv').stat().st_size<1000000
shutil.copyfile(B/'report.py',OUT/'report.py');(R/'report.py.gz').write_bytes(gzip.compress((B/'report.py').read_bytes()))
print('rows',len(rows),'bytes',(OUT/'data.csv').stat().st_size,'full_load_gain',sum(x['kind']=='remaining_regression' and x['arm']=='after' and x['rc']==0 for x in rows))
