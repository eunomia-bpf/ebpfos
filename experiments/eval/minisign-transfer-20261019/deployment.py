"""Make a bounded application-deployment decision with actual future jobs."""
from pathlib import Path
import gzip,importlib.util,json,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measurement import table,table_rows,rows
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import locked,submit_locked

def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/minisign-current.json').read_text());work=Path(state['build']);raw=Path(state['raw'])/'deployment';raw.mkdir(exist_ok=True)
 out=HERE/'deployment';out.mkdir(exist_ok=True)
 # Reusing a known proposal does not erase the preceding application trial.
 cost=sum(int(r['round_ns'])for r in table_rows(HERE,'measurement-runs'))
 for p in (Path(state['raw'])/'deployment-initial/kvm').glob('*/measurement-summary.csv.gz'):
  cost+=int(rows(p)[0]['round_ns'])
 (work/'known-cost-ns').write_text(str(cost))
 plan=json.loads((HERE/'plan.json').read_text());plan['workloads']=[w for w in plan['workloads']if w['name']=='sign-small']
 plan['evolution']=dict(proposal='proposal',reference='original',workload='sign-small',future_jobs=256,known_cost_file='/known-cost-ns',minimum_gain=.05,minimum_win_fraction=.75)
 (work/'deployment-plan.json').write_text(json.dumps(plan));(out/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 files={r['name']:work/r['name']for r in table_rows(HERE,'inputs')};files['plan.json']=work/'deployment-plan.json';files['known-cost-ns']=work/'known-cost-ns'
 table(out,'known-cost',[dict(known_cost_ns=cost,clock='CLOCK_MONOTONIC',scope='six transfer rounds plus both initial deployment pilot rounds;host package/client/VM transport excluded,so total cost lower bound',new_source_proposals=0,offered_deployment='reuse existing verified cap64 policy for packaged minisign',future_jobs=256,minimum_gain=.05,minimum_win_fraction=.75)])
 (out/'analysis.md').write_text('# Bounded minisign deployment decision\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. The agent offers the existing cap64 policy for unchanged packaged signing. A fixed256-job future horizon,5% median benefit and75% qualifying-win threshold are set before this new decision. All six preceding measured guest-round costs are charged,with host preparation/transport excluded andthe earlier memory bootstrap still unamortized. Actual decision andfuture-job readback pending. This reuses one source proposal;it doesnot add a source target orclaim per-process selection.\n')
 with zipfile.ZipFile(raw/'consumed-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  for n,p in files.items():z.write(p,'build/'+n)
  for p in (work/'source').rglob('*'):
   if p.is_file():z.write(p,str(p.relative_to(work)))
  z.write(Path(__file__),'source/'+str(Path(__file__).relative_to(ROOT)))
 with locked(ROOT)as phase:submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in out.iterdir()if p.is_file()],note='WK agent offers the existing cap64 policy for unchanged packaged minisign witha fixed256-job horizon,5%/75% acceptance andall six measured transfer guest rounds charged;actual shared-controller decision/future jobs pending. No new source variant,target orlinked name.')
 spec=importlib.util.spec_from_file_location('minisign_frozen_transport',work/'source/runtime/pipeline.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
 for label,counted in [('counted',True),('priced',False)]:
  target=raw/'kvm'/label
  if target.exists():assert gzip.decompress((target/'controller.rc.gz').read_bytes()).strip()==b'0';continue
  env='RT_MEASURE_OBSERVED=1 RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/observer.o 'if counted else''
  launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n'+env+'/function-measure /function-link /catalog-v0.json /manager.o /output resident /plan.json > /output/client.log 2>&1\necho $? > /output/controller.rc\n'
  (raw/(label+'-launch.sh.gz')).write_bytes(gzip.compress(launch.encode(),mtime=0));begin=time.monotonic_ns()
  try:transport.guest(work/'guests',raw/'kvm',image,files,launch,label,memory_mib=4096,timeout_seconds=600,retire_staging=True)
  finally:(raw/(label+'-host.json.gz')).write_bytes(gzip.compress(json.dumps(dict(elapsed_ns=time.monotonic_ns()-begin,clock='CLOCK_MONOTONIC')).encode(),mtime=0))
  assert gzip.decompress((target/'controller.rc.gz').read_bytes()).strip()==b'0'
  assert len(rows(target/'measurement-jobs.csv.gz'))==356
  print(label+' actual deployment KVM completed',flush=True)

if __name__=='__main__':main()
