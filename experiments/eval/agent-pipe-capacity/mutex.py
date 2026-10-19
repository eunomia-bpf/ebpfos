"""Re-measure pipe callers with actual compiled mutex bodies, unchanged checks."""
from pathlib import Path
import gzip,json,subprocess,time,sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from per_function_native import without_root

def main():
 s=json.loads((ROOT/'.build/wk-whole-kernel/agent-pipe-current.json').read_text());w=Path(s['build']);r=Path(s['raw'])
 out=r/'mutex-composed';out.mkdir();units=w/'mutex-inputs';units.mkdir();commands=[];rows=[]
 for original,new in [(7,9),(8,10)]:
  source=w/'composed-inputs'/f'{original}.bc'
  for provider in [4984,4961]:
   dest=units/f'{new}-{provider}.bc'
   argv=['llvm-link-18',str(source),'-','-o',str(dest)]
   p=subprocess.run(argv,input=gzip.decompress((ROOT/f'results/wk-open-image-20261018T152115Z/units/{provider}.bc.gz').read_bytes()),capture_output=True)
   commands.append(dict(argv=argv,rc=p.returncode,stderr=p.stderr.decode(errors='replace')))
   p.check_returncode();source=dest
  rows.append(dict(id=new,function='pipe_fcntl',source=str(source),module='fs',component_closure=True))
 manifest=w/'mutex-manifest.json';manifest.write_text(json.dumps(rows))
 definition=(w/'caller-native.def').read_text()
 for name in ['mutex_lock','mutex_unlock']:definition=without_root(definition,name)
 native=w/'mutex-native.def';native.write_text(definition)
 argv=json.loads(gzip.decompress((r/'source-complete-command-start.json.gz').read_bytes()))['argv']
 for key,value in [('--manifest',manifest),('--work',w/'mutex-composed'),('--out',out),('--native-set',native)]:argv[argv.index(key)+1]=str(value)
 (out/'composition-commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode(),mtime=0))
 (out/'command-start.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv)).encode(),mtime=0))
 (out/'runner.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 begin=time.monotonic_ns();p=subprocess.run(argv,cwd=ROOT,capture_output=True)
 (out/'command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode,elapsed_ns=time.monotonic_ns()-begin)).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
 print(p.returncode,(p.stdout+p.stderr).decode(errors='replace')[-4000:],flush=True)
if __name__=='__main__':main()
