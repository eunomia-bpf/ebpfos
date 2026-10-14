from pathlib import Path
import gzip,json,re,csv,sys,hashlib,shutil
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-finite-readers-20261014';R=ROOT/'results/u-finite-readers-20261014';OUT=ROOT/'experiments/u-imports/finite-readers-20261014';sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import verdicts
from run import verifier_failure
rows=[];summary={}
def append(**kw):
 d=dict(kind='',function='',arm='',rc='',own_body='',new_own='',new_complete='',failure='',processed='',case='',detail='',object_sha256='',authority_sha256='',receipt='');d.update(kw);rows.append(d)
for x in json.load(gzip.open(R/'objects.json.gz','rt')):
 n=x['function'];d=B/n;changed=(d/'before.o').read_bytes()!=(d/'after.o').read_bytes();assert(d/'before.fields').read_bytes()==(d/'after.fields').read_bytes();verdict={}
 for arm in ['before','after']:
  paths=list(R.glob('stats-*-'+n+'-'+arm+'.json.gz'));reused=not paths
  if reused:
   assert n=='pcpu_chunk_refresh_hint' and arm=='before' and not changed
   paths=list(R.glob('stats-*-'+n+'-after.json.gz'))
  p=paths[0];m=json.load(gzip.open(p,'rt'));v=gzip.open(p.with_name(p.name.replace('.json.gz','.verifier.gz')),'rt').read();o='admitted' if m['rc']==0 else 'not_measured'
  if changed:
   verbose=gzip.open(next(R.glob('verbose-*-'+n+'-'+arm+'*.verifier.gz')),'rt').read();own=next((z for z in verdicts(verbose,m['rc']!=0,verifier_failure) if z['function']==n),None);o=own['verdict'] if own else 'not_checked'
  match=re.search(r'processed (\d+) insns',v,re.I);verdict[arm]=dict(rc=m['rc'],own=o)
  append(kind=x['cohort'],function=n,arm=arm,rc=m['rc'],own_body=o,failure=verifier_failure(v)[0] if m['rc'] else '',processed=match.group(1) if match else '',object_sha256=hashlib.sha256((d/(arm+'.o')).read_bytes()).hexdigest(),authority_sha256=hashlib.sha256((d/(arm+'.fields')).read_bytes()).hexdigest(),receipt=str(p.relative_to(ROOT)),detail='Identical candidate bytes/authority; before attempt timed out at 60 seconds' if reused else ('changed' if changed else 'unchanged'))
 own_gain=int(changed and verdict['after']['own']=='admitted' and verdict['before']['own']!='admitted');full_gain=int(verdict['after']['rc']==0 and verdict['before']['rc']!=0);summary.setdefault(x['cohort'],[0,0,0]);summary[x['cohort']][0]+=1;summary[x['cohort']][1]+=own_gain;summary[x['cohort']][2]+=full_gain
 append(kind='delta',function=n,new_own=own_gain,new_complete=full_gain,detail=x['cohort'])
a=[x.strip() for x in gzip.open(R/'fixture-after-records.gz','rt') if x.startswith('RESULT,')];n=[x.strip() for x in gzip.open(R/'fixture-native-records.gz','rt') if x.startswith('RESULT,')];assert a==n and len(a)==2048
for case,line in enumerate(a):append(kind='native_differential',function='reader_scan',arm='after/native',rc=0,case=case,detail=line)
for control in ['test_finite_read_calls','test_periodic_read_calls','test_finite_memory_loop_iterators','test_sequential_loop_iterators']:
 p=R/(control+('-controls-final.gz' if control=='test_finite_read_calls' else '-controls.gz'))
 for line in gzip.open(p,'rt'):
  if line.startswith('case=') or re.match(r'[^,]+,\d*[-]?\d*,[01]$',line.strip()):append(kind='host_control',function=control,arm='after',rc=0,detail=line.strip())
for arm in ['before','after','native']:
 rc=gzip.open(R/('fixture-'+arm+'-rc.gz'),'rt').read().strip();v=gzip.open(R/('fixture-'+arm+'-verifier.log.gz'),'rt').read() if arm!='native' else ''
 append(kind='fixture',function='reader_scan',arm=arm,rc=rc,own_body='executed' if rc=='0' else 'not_executed',failure=verifier_failure(v)[0] if rc!='0' else '',detail='2048 complete records' if rc=='0' else '0 executions')
with (OUT/'data.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
assert (OUT/'data.csv').stat().st_size<1000000
for n in ['rebuild.py','prepare.py','scope.py','verbose.py','fixture.py','report.py']:
 shutil.copyfile(B/n,OUT/n);(R/(n+'.gz')).write_bytes(gzip.compress((B/n).read_bytes()))
(R/'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()));print(summary,'rows',len(rows),'bytes',(OUT/'data.csv').stat().st_size)
