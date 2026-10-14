"""Diagnostic readback of an invalid image-binding comparison; counts are not admission evidence."""
import gzip,json,re,csv,sys
from pathlib import Path
ROOT=Path('/workspaces/repository');R=ROOT/'results/u-core-registration-20261014';sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from run import verifier_failure,classify
from subprograms import verdicts
rows=[]
for x in json.load(gzip.open(R/'objects.json.gz','rt')):
 n=x['function'];r={'function':n}
 for arm in ['before','after']:
  p=next(R.glob(arm+'-group-*-'+n+'-'+arm+'.json.gz'));m=json.load(gzip.open(p,'rt'));v=gzip.open(p.with_name(p.name.replace('.json.gz','.verifier.gz')),'rt').read();o=next((c for c in verdicts(v,m['rc']!=0,verifier_failure) if c['function']==n),None);f,insn=('',None) if not m['rc'] else verifier_failure(v)
  r[arm]=dict(rc=m['rc'],own=o['verdict'] if o else 'not_checked',failure=f,cause=classify(f),checks=verdicts(v,m['rc']!=0,verifier_failure))
 rows.append(r)
(R/'verdicts.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
print('group',len(rows),'before own',sum(x['before']['own']=='admitted' for x in rows),'after own',sum(x['after']['own']=='admitted' for x in rows),'new',sum(x['before']['own']!='admitted' and x['after']['own']=='admitted' for x in rows),'full',sum(x['before']['rc']==0 for x in rows),sum(x['after']['rc']==0 for x in rows))
for x in rows:
 if x['after']['own']=='admitted' or x['before']['failure']!=x['after']['failure']:print(x['function'],[(a,x[a]['rc'],x[a]['own'],x[a]['failure']) for a in ['before','after']])
