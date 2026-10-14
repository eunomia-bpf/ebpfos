from pathlib import Path
import gzip,json,re,csv,hashlib,subprocess
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-affine-read-states-20261014';R=ROOT/'results/u-affine-read-states-20261014';OUT=ROOT/'experiments/u-imports/affine-read-states-20261014'
rows=[]
def add(**kw):
 d=dict(kind='',function='',arm='',rc='',newly_admitted='',failure='',processed='',detail='',receipt='');d.update(kw);rows.append(d)
for x in json.load(gzip.open(R/'objects.json.gz','rt')):
 for arm in ['before','after']:
  p=R/f"scope-{x['id']}-{arm}.json.gz";m=json.load(gzip.open(p,'rt'));v=gzip.open(p.with_name(p.name.replace('.json.gz','.verifier.gz')),'rt').read();assert m['stage']=='load' and not m['verifier_log_full']
  match=re.search(r'processed (\d+) insns',v);failure=next((z for z in v.splitlines() if 'infinite loop detected' in z or 'jumps is too complex' in z),'')
  add(kind='loop_group',function=x['function'],arm=arm,rc=m['rc'],newly_admitted=0,failure=failure,processed=match.group(1) if match else '',detail='object_sha256='+x[arm+'_sha256']+'; diagnostic_level='+str(m['verifier_log_level']),receipt=str(p.relative_to(ROOT)))
  (R/(str(x['id'])+'-'+arm+'.o.gz')).write_bytes(gzip.compress((B/str(x['id'])/(arm+'.o')).read_bytes()))
a=[x.strip() for x in gzip.open(R/'fixture-after-records.gz','rt') if x.startswith('RESULT,')];n=[x.strip() for x in gzip.open(R/'fixture-native-records.gz','rt') if x.startswith('RESULT,')];assert a==n and len(a)==2048
for i,line in enumerate(a):add(kind='native_differential',function='affine_scan',arm='after/native',rc=0,detail=str(i)+';'+line,receipt='results/u-affine-read-states-20261014/fixture-after-records.gz')
for p in [R/'controls.gz',*R.glob('test_*-controls.gz')]:
 for line in gzip.open(p,'rt'):
  if line.startswith(('case=','irreducible_transition=')) or re.match(r'[^,]+,[^,]+,[01]$',line.strip()):add(kind='host_control',arm='after',rc=0,detail=line.strip(),receipt=str(p.relative_to(ROOT)))
for arm in ['before','after','native']:add(kind='fixture',function='affine_scan',arm=arm,rc=gzip.open(R/('fixture-'+arm+'-rc.gz'),'rt').read().strip(),detail='2048 complete records' if arm!='before' else 'load refused; 0 executions',receipt='results/u-affine-read-states-20261014/fixture-'+arm+'-rc.gz')
with (OUT/'data.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
assert (OUT/'data.csv').stat().st_size<1000000
identity={}
for label,p in [('before_plugin',ROOT/'.build/u-current-loops-20261014/after.so'),('after_plugin',B/'after.so'),('compact_loader',ROOT/'.build/u-loop-regressions-20261014/stats-loader'),('scope_image',ROOT/'.build/p-native-body-retention-20261014/image/arch/x86/boot/bzImage'),('fixture_image',ROOT/'.build/wk-typed-store-20261014T092314Z/image/arch/x86/boot/bzImage'),('native_image',Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage'))]:identity[label]=dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
(R/'identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))
for p in OUT.glob('*.py'):(R/(p.name+'.gz')).write_bytes(gzip.compress(p.read_bytes()))
for n in ['fixture-before.o','fixture-after.o','fixture-source.bc','fixture-collision.bc']:(R/(n+'.gz')).write_bytes(gzip.compress((B/n).read_bytes()))
(R/'affine_state_entry.c.gz').write_bytes(gzip.compress((ROOT/'tests/typed-kernel-memory/affine_state_entry.c').read_bytes()))
a=['llvm-objdump-18','-d',str(B/'fixture-after.o')];p=subprocess.run(a,capture_output=True);p.check_returncode();(R/'fixture-assembly.gz').write_bytes(gzip.compress(json.dumps(dict(argv=a,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));assert p.stdout.count(b'&= 0xf')>=2
print('rows',len(rows),'bytes',(OUT/'data.csv').stat().st_size,identity['after_plugin'])
