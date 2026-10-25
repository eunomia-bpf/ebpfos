"""Two independent probe-free placements of the already measured versions."""
from pathlib import Path
import csv,gzip,importlib.util,json,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/agent-applications-current.json'

def main():
 state=json.loads(STATE.read_text());raw,work=Path(state['raw']),Path(state['build'])
 files={r['name']:work/r['name']for r in csv.DictReader((HERE/'inputs.csv').open())}
 spec=importlib.util.spec_from_file_location('transfer_frozen_transport',work/'source/runtime/link/pipeline.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 (raw/'repeat.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n/function-measure /function-link /catalog-v0.json /manager.o /output resident /plan.json > /output/client.log 2>&1\necho $? > /output/controller.rc\n'
 image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
 for label in ['priced-2','priced-3']:
  assert not(raw/'kvm'/label).exists(),'keep earlier actual placements'
  (raw/(label+'-launch.sh.gz')).write_bytes(gzip.compress(launch.encode(),mtime=0));begin=time.monotonic_ns()
  try:transport.guest(work/'guests',raw/'kvm',image,files,launch,label,memory_mib=4096,timeout_seconds=600,retire_staging=True)
  finally:(raw/(label+'-host.json.gz')).write_bytes(gzip.compress(json.dumps(dict(elapsed_ns=time.monotonic_ns()-begin,clock='CLOCK_MONOTONIC')).encode(),mtime=0))
  assert gzip.decompress((raw/'kvm'/label/'controller.rc.gz').read_bytes()).strip()==b'0'
  state['phase']=label+' actual probe-free placement complete;readback pending';STATE.write_text(json.dumps(state));print(state['phase'],flush=True)

if __name__=='__main__':main()
