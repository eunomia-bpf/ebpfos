"""Resume a frozen census after a reporting failure, retaining compiled bytes."""
import gzip,importlib.util,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).resolve().parent))
import whole_open

def main():
 state=ROOT/'.build/wk-whole-kernel/open-image-current.json';s=json.loads(state.read_text())
 try:os.kill(int(s['pid']),0)
 except ProcessLookupError:pass
 else:raise RuntimeError('the current census is still alive')
 raw=ROOT/s['raw'];build=Path(s['build'])
 # Capture pre-resume execution identity and compiler executable hashes. The
 # frozen controller's ordinary snapshot and P9 keys recheck its inputs.
 identity=json.loads(gzip.decompress((raw/'identity.json.gz').read_bytes()))
 assert identity['git']==s['revision']
 import hashlib
 for name,expected in identity['compiler'].items():
  assert hashlib.sha256((build/name).read_bytes()).hexdigest()==expected,name
 (raw/'resume-identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode(),mtime=0))
 controller=Path(s['argv'][2]);spec=importlib.util.spec_from_file_location('wk_frozen_census',controller)
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 s['pid']=os.getpid();s['phase']='resumed from audited batches after publication failure';state.write_text(json.dumps(s,indent=2)+'\n')
 # Preimporting whole_open selects only the repaired orchestration. The frozen
 # scoped controller still captures/builds the exact recorded compiler pin.
 sys.argv=[str(controller),*s['argv'][3:]]
 import runpy
 runpy.run_path(str(controller),run_name='__main__')
if __name__=='__main__':main()
