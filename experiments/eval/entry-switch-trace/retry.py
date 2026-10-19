"""Keep the unavailable-root boot; reuse every source/body/client input."""
from pathlib import Path
import gzip,json,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));from run import run

def main():
 s=json.loads((ROOT/'.build/wk-whole-kernel/entry-switch-trace-current.json').read_text());raw=Path(s['raw']);work=Path(s['build'])
 (raw/'stock-retry-v2.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0));(raw/'stock-run-v2.py.gz').write_bytes(gzip.compress((HERE/'run.py').read_bytes(),mtime=0))
 names=json.loads((work/'plan.json').read_text());import zipfile
 with zipfile.ZipFile(raw/'consumed-inputs.zip') as z:
  files={n.removeprefix('build/'):work/n.removeprefix('build/') for n in z.namelist() if n.startswith('build/')}
  assert all(z.read('build/'+n)==p.read_bytes() for n,p in files.items())
 image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
 for label,traced,counted in [('traced-v2',True,False),('native-before',False,False),('counted',False,True),('priced',False,False),('native-after',False,False)]:
  # Native client mode is selected explicitly in run, never by fallback.
  run(s,files,names,image,label,traced,counted)
 s['phase']='five matched boots complete plus two tracer-setup diagnostics';(ROOT/'.build/wk-whole-kernel/entry-switch-trace-current.json').write_text(json.dumps(s))
if __name__=='__main__':main()
