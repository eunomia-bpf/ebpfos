"""Update only WK's acceptance row; preserve other lanes' uncommitted rows."""
from pathlib import Path
import datetime,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from publication import locked,submit_locked
DEADLINE=datetime.datetime(2026,10,19,3,26,tzinfo=datetime.timezone.utc).timestamp()
PREFIX='| 8 | Matched cost and usefulness / agent evolution | WK |'
OPEN='bounded global agent loop passes Oct18 21:26–21:51 UTC;broader cost/per-process acceptance open'
CLOSED='bounded global loop passed;broader 21:26–03:26UTC attempt closed unaccepted'

def main():
 while True:
  now=time.time();expired=now>=DEADLINE
  with locked(ROOT)as phase:
   doc=ROOT/'docs/acceptance-pocs.md';live=doc.read_text();lines=live.splitlines();index=next(i for i,l in enumerate(lines)if l.startswith(PREFIX));row=lines[index]
   if row.split('|')[4].strip()not in {OPEN,CLOSED}:
    print('WK acceptance status advanced;preserve newer owner result',flush=True);return
   if 'Cold kfunc follow-up'not in row:
    assert row.endswith(' |')
    row=row[:-2]+' Cold kfunc follow-up: [6KVM/600 real crypto jobs](../experiments/eval/entry-switch-kfunc/analysis.md),35.668% untimed application gain;42 actual cold brackets separate publication1.37–1.69ms/restoration83.38–109.24ms medians from API walls. Stock trace common stopper3.5–3.9us is a separate instrumented span. Neither is binding cost orwhole uninstrumented pause;0 newlinks/agent decisions. |'
   if expired:
    row=row.replace(OPEN,CLOSED)
    row=row.replace('Full PoC remains open until03:26UTC;binding price,isolated pause andper-process memory path remain unmet.','Full PoC window closed03:26UTC:binding-only price,uninstrumented whole pause andper-process memory path unmet. Pipe composed caller still fails actual typed mutex argument atPC23;accounting application proposal rejected. Continue those product blockers;no acceptance orheadline credit inferred.')
   lines[index]=row;updated='\n'.join(lines)+'\n'
   if updated!=live:doc.write_text(updated)
   head=subprocess.check_output(['git','show','HEAD:docs/acceptance-pocs.md'],cwd=ROOT,text=True)
   # Exact other-row comparison catches the observed shared-document capture
   # bug without blocking experiments or changing foreign worktree contents.
   without=lambda text:'\n'.join(l for l in text.splitlines()if not l.startswith(PREFIX))
   if without(head)==without(updated):submit_locked(ROOT,phase,['docs/acceptance-pocs.md'],note='WK acceptance row:measured cold kfunc/application scope retained;broader PoC8 '+('closed unaccepted atits six-hour deadline;product blockers recorded.'if expired else'remains open until03:26UTC.'))
   implementation=ROOT/'docs/implementation.md';current=implementation.read_text()
   committed=subprocess.check_output(['git','show','HEAD:docs/implementation.md'],cwd=ROOT,text=True)
   except_wk=lambda text:'\n'.join(l for l in text.splitlines()if not l.startswith('| WK |'))
   if except_wk(current)==except_wk(committed)and current!=committed:
    submit_locked(ROOT,phase,['docs/implementation.md'])
   remote=subprocess.check_output(['git','show','origin/main:docs/acceptance-pocs.md'],cwd=ROOT,text=True)
   pushed=row in remote.splitlines()
  if expired and pushed:print('WK closed acceptance row pushed;no foreign rows staged',flush=True);return
  if '--watch'not in sys.argv:
   print('own row updated;'+('pushed'if pushed else'publication pending orforeign rows remain;no foreign rows staged'),flush=True);return
  time.sleep(30)

if __name__=='__main__':main()
