"""Finish the three predeclared pairs through the shared runtime, without repeats."""
from pathlib import Path
import gzip,json,subprocess,sys,time,traceback
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/sqlite-scan-heavy-agent-current.json'
RUNNER=ROOT/'experiments/eval/sqlite-process-agent-20261019'
sys.path[:0]=[str(ROOT),str(ROOT/'tools/eval/whole_image')]
from runtime.measure.measurement import table
from publication import submit

def command(script,*args):
 p=subprocess.run([sys.executable,str(script),*map(str,args)],cwd=ROOT)
 if p.returncode:raise RuntimeError(str(script)+' returned '+str(p.returncode))

def main():
 s=json.loads(STATE.read_text());raw=Path(s['raw'])
 assert json.loads(gzip.decompress((raw/'counted-exit.json.gz').read_bytes()))['rc']==0
 assert(HERE/'legacy-default-functional.csv').is_file()
 if 'charged_preparation_ns'not in s:
  end=time.monotonic_ns();s['charged_preparation_ns']=end-s['started_monotonic_ns'];s['pre_primary_monotonic_ns']=end;s['auxiliary_KVM_boots']=2;STATE.write_text(json.dumps(s))
  plan=json.loads((HERE/'plan.json').read_text());plan['charged_preparation_ns']=s['charged_preparation_ns'];plan['cost_scope']='whole current elapsed prefix once, including authoring, both native-default attempts, host failures, counted runtime pair, export and readback; preceding unmeasured inspection/historical construction remain excluded/unamortized';(HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(raw/'charged-pre-primary-plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode(),mtime=0));table(HERE,'charged-preparation',[dict(started_monotonic_ns=s['started_monotonic_ns'],pre_primary_monotonic_ns=end,charged_preparation_ns=s['charged_preparation_ns'],clock='CLOCK_MONOTONIC',scope=plan['cost_scope'])]);submit(ROOT,[HERE/'plan.json',HERE/'charged-preparation.csv'],note='WK32/100 SQLite prices charge whole observed current prefix once before any primary timings; includes source authoring/failed and passed controls, pilot/export/readback. No gate/horizon/workload changes; prior unmeasured inspection/historical construction unamortized.')
 for name in ['priced-1','priced-2','priced-3']:
  if name in s.get('interrupted_primary',[]):continue
  done=raw/(name+'-exit.json.gz')
  if done.exists():assert json.loads(gzip.decompress(done.read_bytes()))['rc']==0,'preserve failed pair; never repeat'
  else:
   deadline=time.strptime(json.loads((HERE/'proposal.json').read_text())['deadline_UTC'],'%Y-%m-%dT%H:%M:%SZ')
   import calendar
   if time.time()>=calendar.timegm(deadline):raise RuntimeError('predeclared six-hour time box expired; preserve actual prefix')
   command(RUNNER/'run.py',name,'--directory',HERE,'--state',STATE)
  command(RUNNER/'report.py','--directory',HERE,'--state',STATE);command(HERE/'summarize.py')
 s=json.loads(STATE.read_text());s.update(phase='available predeclared pairs complete; packed replay pending',rc=0,completed_monotonic_ns=time.monotonic_ns());STATE.write_text(json.dumps(s));command(HERE/'complete.py')

if __name__=='__main__':
 try:main()
 except Exception:
  s=json.loads(STATE.read_text());raw=Path(s['raw']);text=traceback.format_exc();receipt=raw/('driver-failure-'+str(time.time_ns())+'.log.gz');receipt.write_bytes(gzip.compress(text.encode(),mtime=0));s.update(phase='actual study stopped; suffix not credited',rc=1);STATE.write_text(json.dumps(s))
  with(HERE/'analysis.md').open('a')as stream:stream.write('\nActual driver stop: `'+text.strip().splitlines()[-1].replace('`','')+'`. Compressed receipt: `'+str(receipt.relative_to(ROOT))+'`. The actual prefix isretained;no absent suffix orrepeat iscredited.\n')
  for script,args in [(RUNNER/'report.py',['--directory',str(HERE),'--state',str(STATE)]),(HERE/'summarize.py',[])]:subprocess.run([sys.executable,str(script),*args],cwd=ROOT)
  submit(ROOT,[HERE/'analysis.md'],note='WK scan-heavy study stopped; actual failure retained, no absent suffix or retry credited.');raise
