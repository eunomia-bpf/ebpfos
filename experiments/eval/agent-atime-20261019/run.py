"""Run the real shared agent loop; preserve pilots separately from pricing."""
from pathlib import Path
import gzip, importlib.util, json, sys, time, zipfile
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measurement import rows, table


def main():
 state_path=ROOT/'.build/wk-whole-kernel/agent-atime-current.json'
 state=json.loads(state_path.read_text())
 raw,work=Path(state['raw']),Path(state['build'])
 assert state.get('files'), 'Finish host preparation first'
 spec=importlib.util.spec_from_file_location('atime_frozen_transport',work/'source/runtime/pipeline.py')
 transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 files={n:Path(p)for n,p in state['files'].items()}
 retained='--retained-baseline'in sys.argv
 if retained:
  assert state.get('retained_baseline')
  files.update({'catalog-v0.json':work/'retained-catalog-v0.json','retained-v0.o':work/'retained-v0.o','retained-fields-v0.tsv':work/'retained-fields-v0.tsv'})
 sample=work/'sample-plan.json'
 sample.write_text(json.dumps([dict(function='atime_needs_update',slot=0,result_bits=0,scalar_differential=False)]))
 files['sample-plan.json']=sample
 image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
 original=json.loads((work/'plan.json').read_text())
 pilot='--pilot'in sys.argv
 noatime='--noatime'in sys.argv
 plan=dict(original)
 if pilot:
  plan.update(rounds=1,samples=1,warmups=0);plan.pop('evolution',None)
 if noatime:plan.pop('evolution',None)
 execution=raw/('native-noatime'if noatime else 'pilot-retained'if pilot and retained else 'pilot'if pilot else 'measurement')
 attempt=next((a.split('=',1)[1]for a in sys.argv if a.startswith('--attempt=')),None)
 if attempt:execution=execution.with_name(execution.name+'-'+attempt)
 execution.mkdir(exist_ok=True)
 if not pilot and not noatime:
  # Freeze one charged cost for all matched boots, including measured pilot
  # and repair wall. Initial unmeasured diagnostic wall remains explicit.
  known=work/'measurement-known-cost.ns'
  if not known.exists():known.write_text(str(time.monotonic_ns()-state['host_begin_ns']+state['prior_command_ns'])+'\n')
  files['known-cost.ns']=known
 actual_plan=work/('noatime-plan.json'if noatime else 'pilot-plan.json'if pilot else 'measurement-plan.json')
 actual_plan.write_text(json.dumps(plan));files['plan.json']=actual_plan
 # Capture the exact frozen source and derived SDK tools consumed. Canonical
 # IR, BTF and images remain borrowed and are never traversed into this ZIP.
 if not(raw/'compiler-inputs.zip').exists():
  with zipfile.ZipFile(raw/'compiler-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
   for base in [work/'source',work/'runtime-tools']:
    for p in base.rglob('*'):
     if p.is_file()and not p.is_symlink()and 'kernel'not in p.relative_to(base).parts:
      z.write(p,str(p.relative_to(work)))
   for n in ['kop-bindings.so','assembly.so','types.so','kernel-globals.so','null-checks.so','global-bounds.so','percpu-bounds.so']:
    z.write(Path(state['owner_build'])/n,'census-sdk/'+n)
 with zipfile.ZipFile(execution/'consumed-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  for name,p in files.items():z.write(p,'build/'+name)
  for p in [Path(__file__),HERE/'application.c',HERE/'prepare.py',ROOT/'runtime/measurement.py']:
   z.write(p,'source/'+str(p.relative_to(ROOT)))
 labels=[('native-pilot','native',False),('counted-pilot','resident',True)]if pilot else [('counted','resident',True),('native-before','native',False),('priced','resident',False),('native-after','native',False)]
 if noatime:labels=[('native-noatime','native',False)]
 for label,mode,counted in labels:
  target=execution/'kvm'/label
  if target.exists():
   assert gzip.decompress((target/'controller.rc.gz').read_bytes()).strip()==b'0'
   continue
  env='RT_MEASURE_OBSERVED=1 RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/observer.o 'if counted else''
  launch='''/bin/busybox --install -s /bin
mkdir -p /tmp /data
mount -t tmpfs -o relatime tmpfs /data || exit 101
/file-app init || exit 102
'''.replace('-o relatime','-o noatime'if noatime else'-o relatime')+env+'/function-measure /function-link /catalog-v0.json /manager.o /output '+mode+' /plan.json > /output/client.log 2>&1\necho $? > /output/controller.rc\n'
  (execution/(label+'-launch.sh.gz')).write_bytes(gzip.compress(launch.encode(),mtime=0))
  start=time.monotonic_ns()
  try:
   transport.guest(work/'guests',execution/'kvm',image,files,launch,label,memory_mib=4096,timeout_seconds=600,retire_staging=True)
  finally:
   (execution/(label+'-host.json.gz')).write_bytes(gzip.compress(json.dumps(dict(elapsed_ns=time.monotonic_ns()-start,clock='CLOCK_MONOTONIC')).encode(),mtime=0))
  rc=int(gzip.decompress((target/'controller.rc.gz').read_bytes()))
  if rc:raise RuntimeError(label+' controller rc '+str(rc))
  jobs=rows(target/'measurement-jobs.csv.gz')
  for j in jobs:
   application=rows(target/('job-'+j['job']+'.application.csv.gz'))[0]
   expected=0 if noatime or mode=='resident'and j['variant']=='proposal'and j['linked']=='1'else 1000
   assert application['content_and_mtime_pass']=='1'and int(application['atimes_updated'])==expected,(label,j,application)
  state['phase']=label+' real KVM complete;readback pending'
  state_path.write_text(json.dumps(state))
  table(HERE,'progress',[dict(stage=state['phase'],KVM_boots=len(list(raw.glob('**/*-command.json.gz'))),status='actual KVM;counts/decisions require readback',new_linked_names=0)])
  print(label,'complete',len(jobs),'jobs',flush=True)
 print(str(execution),flush=True)

if __name__=='__main__':main()
