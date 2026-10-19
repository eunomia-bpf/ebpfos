"""Close actual pipe caller imports with retained real callee bodies."""
from pathlib import Path
import gzip,json,subprocess,time
ROOT=Path(__file__).resolve().parents[3]
def main():
 s=json.loads((ROOT/'.build/wk-whole-kernel/agent-pipe-current.json').read_text());w=Path(s['build']);r=Path(s['raw'])
 out=r/'composed';out.mkdir(exist_ok=True);units=w/'composed-inputs';units.mkdir(exist_ok=True)
 records=[];commands=[]
 # Borrow the already measured original capable unit through stdin. This is
 # actual compiled source calling the declared ns_capable_common boundary,
 # not a fabricated provider or a new native binding. No canonical file copy.
 capable=gzip.decompress((ROOT/'results/wk-open-image-20261018T152115Z/units/3123.bc.gz').read_bytes())
 for old,new in [(3,7),(4,8)]:
  dest=units/(str(new)+'.bc')
  argv=['llvm-link-18',str(w/'caller-quoted/units'/f'{old}.bc'),'-',str(w/'providers/units/6.bc'),'-o',str(dest)]
  result=subprocess.run(argv,input=capable,capture_output=True)
  commands.append(dict(argv=argv,rc=result.returncode,stderr=result.stderr.decode(errors='replace')))
  if result.returncode:raise RuntimeError(commands[-1])
  records.append(dict(id=new,function='pipe_fcntl',source=str(dest),module='fs',component_closure=True))
 manifest=w/'composed-manifest.json';manifest.write_text(json.dumps(records))
 argv=json.loads(gzip.decompress((r/'source-complete-command-start.json.gz').read_bytes()))['argv']
 for key,value in [('--manifest',manifest),('--work',w/'composed'),('--out',out)]:argv[argv.index(key)+1]=str(value)
 (out/'composition-commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode(),mtime=0))
 (out/'command-start.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv)).encode(),mtime=0))
 (out/'runner.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 begin=time.monotonic_ns();p=subprocess.run(argv,cwd=ROOT,capture_output=True)
 (out/'command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode,elapsed_ns=time.monotonic_ns()-begin)).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
 print(p.returncode,(p.stdout+p.stderr).decode(errors='replace')[-4000:],flush=True)
if __name__=='__main__':main()
