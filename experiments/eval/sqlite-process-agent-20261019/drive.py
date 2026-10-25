"""Complete all three frozen deployment pairs without repeating completed work."""
from pathlib import Path
import gzip,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table
STATE=ROOT/'.build/wk-whole-kernel/sqlite-process-agent-current.json'
def main():
 s=json.loads(STATE.read_text());raw=Path(s['raw']);pilot=json.loads(gzip.decompress((raw/'counted-3-exit.json.gz').read_bytes()));assert pilot['rc']==0
 if 'charged_preparation_ns'not in s:
  cost=[dict(stage='current host restoration/build/repair',wall_ns=s['prep_ns'])]
  for name in ['counted','counted-2','counted-3']:
   result=json.loads(gzip.decompress((raw/(name+'-exit.json.gz')).read_bytes()));cost.append(dict(stage=name+' actual native/compiled pilot wall,including refused routes',wall_ns=result['wall_ns']))
  s['charged_preparation_ns']=sum(r['wall_ns']for r in cost);STATE.write_text(json.dumps(s));table(HERE,'charged-preparation',cost)
  frozen=json.loads((HERE/'plan.json').read_text());frozen['charged_preparation_ns']=s['charged_preparation_ns'];frozen['pilot_charge']='all three actual pilot native/compiled pair walls added before first priced pair;failed routes retained';(HERE/'plan.json').write_text(json.dumps(frozen,indent=2)+'\n');(raw/'charged-pre-primary-plan.json.gz').write_bytes(gzip.compress(json.dumps(frozen).encode(),mtime=0))
  with(HERE/'analysis.md').open('a')as f:f.write('\nBefore the first priced pair,[charged preparation](charged-preparation.csv) adds all three actual pilot pair walls,including both failed pairs,to the original measured host setup/repair. The initial frozen plan remains underfrozen-plan.json.gz;the charged-pre-primary-plan.json.gz only increases the known cost. Workloads,32blocks,5%/24wins,10,000 future pairs andthree replicas are unchanged. This is a conservative current-attempt charge,not net profit oramortization ofhistorical source/kernel construction.\n')
 for name in ['priced-1','priced-2','priced-3']:
  done=raw/(name+'-exit.json.gz')
  if done.exists():assert json.loads(gzip.decompress(done.read_bytes()))['rc']==0,'preserve the failed pair;do not repeat it'
  else:subprocess.run([sys.executable,str(HERE/'run.py'),name],cwd=ROOT,check=True)
  subprocess.run([sys.executable,str(HERE/'report.py')],cwd=ROOT,check=True)
 s=json.loads(STATE.read_text());s.update(phase='three primary pairs complete;publication/replay/retirement pending');STATE.write_text(json.dumps(s));print('all three deployment pairs complete',flush=True)
if __name__=='__main__':main()
