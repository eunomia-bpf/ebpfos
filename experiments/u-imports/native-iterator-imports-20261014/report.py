from pathlib import Path
import gzip,json,re,csv,hashlib
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-current-loops-20261014';R=ROOT/'results/u-current-loops-20261014';OUT=ROOT/'experiments/u-imports/native-iterator-imports-20261014'
rows=[]
def add(**kw):
 d=dict(kind='',function='',arm='',rc='',newly_admitted='',failure='',processed='',detail='',receipt='');d.update(kw);rows.append(d)
for x in json.load(gzip.open(R/'objects.json.gz','rt')):
 for arm in ['before','after']:
  p=R/f"scope-{x['id']}-{arm}.json.gz"
  if x['id']==13789 and arm=='after':p=R/'retry-root.json.gz'
  m=json.load(gzip.open(p,'rt'));v=gzip.open(p.with_name(p.name.replace('.json.gz','.verifier.gz')),'rt').read();assert m['stage']=='load' and not m['verifier_log_full']
  match=re.search(r'processed (\d+) insns',v);failure=next((z for z in v.splitlines() if 'infinite loop detected' in z or 'jumps is too complex' in z),'')
  add(kind='loop_group',function=x['function'],arm=arm,rc=m['rc'],newly_admitted=0,failure=failure,processed=match.group(1) if match else '',detail='object_sha256='+x[arm+'_sha256']+'; diagnostic_level='+str(m['verifier_log_level']),receipt=str(p.relative_to(ROOT)))
a=[x.strip() for x in gzip.open(R/'fixture-after-records.gz','rt') if x.startswith('RESULT,')];n=[x.strip() for x in gzip.open(R/'fixture-native-records.gz','rt') if x.startswith('RESULT,')];assert a==n and len(a)==2048
for i,line in enumerate(a):add(kind='native_differential',function='nested_scan',arm='after/native',rc=0,detail=str(i)+';'+line,receipt='results/u-current-loops-20261014/fixture-after-records.gz')
for line in gzip.open(R/'controls.gz','rt'):
 if not line.startswith('{') and line.strip():add(kind='host_control',arm='after',rc=0,detail=line.strip(),receipt='results/u-current-loops-20261014/controls.gz')
for arm in ['before','after','native']:add(kind='fixture',function='nested_scan',arm=arm,rc=gzip.open(R/('fixture-'+arm+'-rc.gz'),'rt').read().strip(),detail='2048 records' if arm!='before' else 'load refused; no execution',receipt='results/u-current-loops-20261014/fixture-'+arm+'-rc.gz')
with (OUT/'data.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
assert (OUT/'data.csv').stat().st_size<1000000
identity={}
for label,p in [('loop_plugin',B/'after.so'),('loader',ROOT/'.build/wk-busybox-open-scope-20261014T065004Z/loader'),('compact_loader',ROOT/'.build/u-loop-regressions-20261014/stats-loader'),('scope_image',ROOT/'.build/p-native-body-retention-20261014/image/arch/x86/boot/bzImage'),('fixture_image',ROOT/'.build/p-binding-target-bulk-20261014/image/arch/x86/boot/bzImage'),('native_image',Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage'))]:identity[label]=dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
(R/'identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))
for p in OUT.glob('*.py'):(R/(p.name+'.gz')).write_bytes(gzip.compress(p.read_bytes()))
print('rows',len(rows),'bytes',(OUT/'data.csv').stat().st_size,identity['loop_plugin'])
