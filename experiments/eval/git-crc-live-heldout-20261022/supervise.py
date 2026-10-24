#!/usr/bin/env python3
"""Keep the long KVM trial owned by a detached supervisor, with real exit status."""
import argparse,gzip,json,os,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(path,value):
 path.write_bytes(gzip.compress(json.dumps(value).encode()))
def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--detach',action='store_true')
 parser.add_argument('--runner',choices=['run.py'],default='run.py')
 parser.add_argument('--out',type=Path,required=True)
 parser.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'))
 args,extra=parser.parse_known_args();out=args.out.absolute();args.raw_root.mkdir(parents=True,exist_ok=True)
 if args.detach:
  argv=[sys.executable,str(Path(__file__).resolve()),'--runner',args.runner,'--out',str(out),'--raw-root',str(args.raw_root),*extra]
  log=args.raw_root/(out.name+'-supervisor.log')
  with log.open('ab')as stream:process=subprocess.Popen(argv,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
  print(json.dumps(dict(supervisor_pid=process.pid,out=str(out),log=str(log))),flush=True);return
 log=args.raw_root/(out.name+'-runner.log');started=time.monotonic_ns()
 with log.open('wb')as stream:
  process=subprocess.Popen([sys.executable,HERE/args.runner,'--out',out,'--raw-root',args.raw_root,*extra],cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
  while process.poll()is None:
   if(out/'state.json.gz').exists():
    packed(out/'supervisor-heartbeat.json.gz',dict(supervisor_pid=os.getpid(),runner_pid=process.pid,runner_alive=True,elapsed_ns=time.monotonic_ns()-started))
   time.sleep(5)
  code=process.wait()
 if out.exists():
  (out/'supervised-runner.log.gz').write_bytes(gzip.compress(log.read_bytes()))
  (out/'supervise.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
  packed(out/'supervisor-exit.json.gz',dict(supervisor_pid=os.getpid(),runner_pid=process.pid,runner_alive=False,returncode=code,elapsed_ns=time.monotonic_ns()-started))
  if code:
   state=json.loads(gzip.decompress((out/'state.json.gz').read_bytes()))
   state.update(complete=False,phase='stopped',error=f'runner exited with status {code}; see supervised-runner.log.gz')
   packed(out/'state.json.gz',state)
 if not code:
  dest=Path(extra[extra.index('--report-dir')+1])if'--report-dir'in extra else HERE
  for script,tail in [('audit.py',[]),('report.py',['--report-dir',dest]),('audit.py',['--report',dest/'results.csv']),('report.py',['--report-dir',dest])]:
   subprocess.run(list(map(str,[sys.executable,HERE/script,out,*tail])),cwd=ROOT,check=True)
 raise SystemExit(code)
if __name__=='__main__':main()
