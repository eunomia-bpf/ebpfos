"""Capture independent MONOTONIC entry/return timestamps; no local durations."""
from pathlib import Path
import gzip,json,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));from run import run

def main():
 s=json.loads((ROOT/'.build/wk-whole-kernel/entry-switch-trace-current.json').read_text());raw=Path(s['raw']);work=Path(s['build'])
 (raw/'raw-event-run.py.gz').write_bytes(gzip.compress((HERE/'run.py').read_bytes(),mtime=0));(raw/'raw-event-launch.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 with zipfile.ZipFile(raw/'consumed-inputs.zip') as z:files={n.removeprefix('build/'):work/n.removeprefix('build/') for n in z.namelist() if n.startswith('build/')}
 files['capture']=work/'capture';plan=json.loads((work/'plan.json').read_text())
 image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
 for label in ['traced-ns-0','traced-ns-1']:
  run(s,files,plan,image,label,True,False,True)
  assert gzip.decompress((raw/'kvm'/label/'trace-capture.rc.gz').read_bytes()).strip()==b'0'
 s['phase']='six priced/native/count controls and three traced copies completed;raw endpoint readback pending'
 (ROOT/'.build/wk-whole-kernel/entry-switch-trace-current.json').write_text(json.dumps(s))
if __name__=='__main__':main()
