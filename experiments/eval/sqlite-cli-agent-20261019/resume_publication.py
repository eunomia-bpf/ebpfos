"""Resume only checked publication/retirement after the priority-lock repair."""
from pathlib import Path
import gzip,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/sqlite-cli-current.json'

def main():
 state=json.loads(STATE.read_text());raw=Path(state['raw']);assert state.get('primary_tables')==18
 for name in ['integrate','retire']:
  args=[sys.executable,str(HERE/(name+'.py'))];begin=time.monotonic_ns();p=subprocess.run(args,capture_output=True)
  path=raw/('resumed-'+name+'.json.gz')if raw.exists()else STATE.parent/('sqlite-cli-resumed-'+name+'.json.gz');assert not path.exists(),'retain earlier repair attempt'
  path.write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode,elapsed_ns=time.monotonic_ns()-begin,new_KVM_calls=0,new_compiler_calls=0)).encode()+b'\n'+p.stdout+p.stderr,mtime=0));print(name,'rc',p.returncode,p.stdout.decode()[-1500:],flush=True)
  if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace')[-3000:])

if __name__=='__main__':main()
