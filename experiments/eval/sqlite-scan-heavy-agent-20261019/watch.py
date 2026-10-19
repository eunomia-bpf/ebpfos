"""Keep an explicit owner for the long fixed trial; never repeat a partial pair."""
from pathlib import Path
import argparse,gzip,json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/sqlite-scan-heavy-agent-current.json'
sys.path[:0]=[str(ROOT),str(ROOT/'experiments/wk-whole-kernel')]
from publication import submit

def active_children(work):
 for p in Path('/proc').iterdir():
  if not p.name.isdigit()or int(p.name)==os.getpid():continue
  try:args=(p/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
  except OSError:continue
  if str(work)in args or str(HERE/'complete.py')in args:return True
 return False

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--driver-pid',type=int,required=True);args=parser.parse_args();driver=args.driver_pid
 while True:
  s=json.loads(STATE.read_text())
  if s['phase'].startswith('pushed;'):return
  if s.get('rc')==1:
   raw=Path(s['raw']);files=sorted(raw.glob('driver-failure-*.log.gz'));cause=gzip.decompress(files[-1].read_bytes()).decode(errors='replace').strip().splitlines()[-1]if files else s['phase'];p=HERE/'analysis.md'
   with p.open('a')as stream:stream.write('\nThe durable driver watch observes a terminal stop: `'+cause.replace('`','')+'`. Actual prefix remains;no unexecuted suffix orrepeat iscredited.\n')
   for script,arguments in [(ROOT/'experiments/eval/sqlite-process-agent-20261019/report.py',['--directory',str(HERE),'--state',str(STATE)]),(HERE/'summarize.py',[])]:subprocess.run([sys.executable,str(script),*arguments],cwd=ROOT)
   submit(ROOT,[p],note='WK long trial watch records terminal driver failure andactual exported prefix; no absent suffix,rerun oracceptance credited.');return
  try:alive=b'drive.py'in(Path('/proc')/str(driver)/'cmdline').read_bytes()
  except OSError:alive=False
  if not alive and not active_children(Path(s['build'])):
   raw=Path(s['raw']);partial=[name for name in ['priced-1','priced-2','priced-3']if name not in s.get('interrupted_primary',[])and(raw/name).exists()and not(raw/(name+'-exit.json.gz')).exists()]
   if partial:
    s.update(phase='driver disappeared with partial pair; no automatic repeat',rc=1);STATE.write_text(json.dumps(s));continue
   with(ROOT/'.build/wk-whole-kernel/sqlite-heavy-driver-resume.log').open('ab')as log:p=subprocess.Popen([sys.executable,str(HERE/'drive.py')],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
   driver=p.pid
  time.sleep(20)

if __name__=='__main__':main()
