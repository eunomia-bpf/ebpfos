#!/usr/bin/env python3
"""Extract the October 20 layout and link-detachment evidence; no execution."""
import csv,gzip,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]

def extract(name,rows):
 rows=list(rows)
 with (HERE/name).open('w',newline='') as stream:
  writer=csv.DictWriter(stream,list(rows[0]),lineterminator="\n");writer.writeheader();writer.writerows(rows)

def records(run,mode,file):
 path=ROOT/'results'/run/mode/(file+'.gz')
 return list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))

def main():
 layout='rt-sha-layout-20261020-06'
 extract('layout-results.csv',({'mode':mode,**row} for mode in ('native','compiled') for row in records(layout,mode,'results.csv')))
 extract('layout-states.csv',({'mode':mode,**row} for mode in ('native','compiled') for row in records(layout,mode,'migrations.csv')))
 extract('layout-timings.csv',({'mode':mode,**row} for mode in ('native','compiled') for row in records(layout,mode,'timings.csv')))
 extract('detach-results.csv',({'run':run,'mode':mode,**row} for run in ('rt-sha-detach-counterexample-20261020-01','rt-sha-detach-fixed-20261020-01') for mode in ('native','compiled') for row in records(run,mode,'results.csv')))
 regressions=('rt-sha-switch-detach-regression-20261020-01','rt-sha-effects-detach-regression-20261020-01')
 extract('layout-regressions.csv',({'run':run,'mode':mode,**row} for run in regressions for mode in ('native','compiled') for row in records(run,mode,'results.csv')))
 extract('layout-regression-effects.csv',({'mode':mode,**row} for mode in ('native','compiled') for row in records(regressions[1],mode,'effects.csv')))
 attempts=[
  ('rt-sha-layout-20261020-01',0,'host refusal','SHA256 source global requires allocation relayout; choose SHA224 in same group'),
  ('rt-sha-layout-20261020-02',0,'host refusal','retained source ABI metadata still describes old SHA224 type'),
  ('rt-sha-layout-20261020-03',1,'native setup failure','unused shared maps removed from manager; reuse unchanged base maps'),
  ('rt-sha-layout-20261020-04',2,'compiled recovery pending','deferred link release blocks immediate rollback rebind; admission remains closed'),
  ('rt-sha-layout-20261020-05',2,'finite differential passes','four cold reentries finish inverse; still uses descriptor close before explicit detach repair'),
  ('rt-sha-detach-counterexample-20261020-01',2,'counterexample reproduced','legacy runtime admits32 wrong-version calls before manager return; native0'),
  ('rt-sha-detach-image-20261020',0,'image rebuilt','first catalog format refused; C-format baseline catalog links frozen L1 commit'),
  ('rt-sha-detach-fixed-20261020-01',2,'PASS','both guests0 wrong versions in32 calls before inverse return'),
  (layout,2,'PASS','generated forward/inverse and publication failure recovery agree'),
  (regressions[0],2,'PASS','code-only switching regression'),
  (regressions[1],2,'PASS','export journal regression'),
  ('rt-sha-layout-host-20261020',0,'host diagnostics PASS','two valid caller accepts;two old caller refusals;two native-host value checks'),
 ]
 extract('layout-attempts.csv',(dict(run=run,kvm_boots=boots,outcome=outcome,evidence=reason) for run,boots,outcome,reason in attempts))
 # Successful current runs must use the actual newly built image, not the
 # source extraction run's image copied through its compiler recipe.
 identities=[]
 for run in (layout,'rt-sha-detach-fixed-20261020-01',*regressions):
  p=ROOT/'results'/run
  context=json.loads(gzip.decompress((p/'context.json.gz').read_bytes()))
  for kind,values in [('compiler',context['compiler']),('image',{context['image']:context['image_sha256']}),('bootstrap library',{context['libbpf']:context['libbpf_sha256']})]:
   identities.extend(dict(run=run,kind=kind,path=path,sha256=sha) for path,sha in values.items())
  for file in ('cases.csv','results.csv',*(['migrations.csv'] if run==layout else [])):
   assert gzip.decompress((p/'native'/(file+'.gz')).read_bytes())==gzip.decompress((p/'compiled'/(file+'.gz')).read_bytes())
 extract('layout-identities.csv',identities)
 for path in HERE.glob('layout-*.csv'):assert path.stat().st_size<=1_000_000
 print('layout, detachment and both regression extracts match retained KVM output')

if __name__=='__main__':main()
