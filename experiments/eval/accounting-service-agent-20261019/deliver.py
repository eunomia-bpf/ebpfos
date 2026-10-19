"""Finish the owned study, publish its synthesis, then retire pushed duplicates."""
from pathlib import Path
import json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent

def main():
 state=ROOT/'.build/wk-whole-kernel/accounting-service-current.json';producer=int((ROOT/'.build/wk-whole-kernel/service-study-continuation.pid').read_text())
 while not json.loads(state.read_text())['phase'].startswith('six primary KVM/all checks/packed replay verified;'):
  try:os.kill(producer,0)
  except ProcessLookupError:raise RuntimeError('owned fixed-arm producer stopped before final checks;retain raw and repair actual failure')
  time.sleep(20)
 subprocess.run([sys.executable,str(HERE/'integrate.py')],cwd=ROOT,check=True)
 prefix=str(HERE.relative_to(ROOT))+'/'
 while True:
  phase=json.loads((ROOT/'.build/wk-whole-kernel/publication.json').read_text())
  if not any(name.startswith(prefix)for name in phase.get('paths',{})):break
  time.sleep(20)
 subprocess.run([sys.executable,str(HERE/'retire.py')],cwd=ROOT,check=True)
 print('Six primary arms, synthesis, exact pushed data and post-retirement replay complete',flush=True)
if __name__=='__main__':main()
