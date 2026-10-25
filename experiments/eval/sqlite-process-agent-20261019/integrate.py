"""Refresh the main usefulness result from completed deployment pairs only."""
from pathlib import Path
import csv,json,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;MAIN=ROOT/'experiments/eval/usefulness-main'
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table,table_rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked
def main():
 decisions=[r for r in table_rows(HERE,'decisions')if r['run'].startswith('priced')and r['arm']=='compiled'];pop=table_rows(HERE,'application-contrasts');rows=[]
 for d in decisions:
  contrasts={r['reference']:r for r in pop if r['run']==d['run']and r['arm']=='compiled'};native=contrasts['native'];best=min(contrasts.values(),key=lambda r:int(r['reference_upper_median_ns']))
  rows.append(dict(run=d['run'],native_gain_percent=native['gain_percent'],best_uniform=best['reference'],best_uniform_gain_percent=best['gain_percent'],conservative_gain_percent=d['gain_percent'],conservative_five_percent_wins=d['wins'],samples=32,keep=d['keep'],future_pairs=d['future_pairs'],future_CLI_jobs=2*int(d['future_pairs']),charged_seconds=int(d['charged_ns'])/1e9,projected_credit_seconds=int(d['projected_credit_ns'])/1e9))
 if not rows:return
 table(HERE,'main-intake',rows);n=len(rows);keeps=sum(r['keep']=='1'for r in rows);native_pairs=sum(int(r['future_pairs'])for r in rows if r['keep']=='0');selected_pairs=sum(int(r['future_pairs'])for r in rows if r['keep']=='1');gains=[float(r['native_gain_percent'])for r in rows]
 statement=f'WK packaged-process deployment:{n}/3 priced pairs complete;native gain{min(gains):.3f}–{max(gains):.3f}%,{keeps}keeps;future {selected_pairs} selected/{native_pairs} native pairs.'
 marker='<!-- WK PACKAGED PROCESS DEPLOYMENT -->';end='<!-- END WK PACKAGED PROCESS DEPLOYMENT -->'
 block=marker+'\n\nThe [new packaged per-process deployment](../sqlite-process-agent-20261019/analysis.md) nowadds an actual agent decision after verification,live task selection andmeasurement onthe unchanged SQLite CLI. **'+statement+'** Each future pair comprises two CLI jobs. The shared public runtime rechecks both real mmap graphs andselects eager scan/unchanged indexed process groups;all fixed criteria and10,000 future pairs percopy remain. This reuses an existing proposal,not a newsource target orlinked name.\n\n| Copy | Native gain | Best uniform gain | Conservative gain /5%-wins | Decision | Charged /credit |\n|---|---:|---:|---:|---|---:|\n'
 for r in rows:block+='|'+r['run']+'|'+f'{float(r["native_gain_percent"]):.3f}%|{float(r["best_uniform_gain_percent"]):.3f}%|{float(r["conservative_gain_percent"]):.3f}% /{r["conservative_five_percent_wins"]}/32|'+('keep'if r['keep']=='1'else'rollback')+'|'+f'{r["charged_seconds"]:.3f}s /{r["projected_credit_seconds"]:.3f}s|\n'
 block+='\nAll application,ordinary-cycle andworker selection prices use CLOCK_MONOTONIC_RAW. Current setup/pilot fees use host CLOCK_MONOTONIC andremain separate measured durations. The known231.182s charge includes missing-header repair andboth refused two-boot dynamic-library pilots,plus the successful counted pair;historical source/compiler/kernel cost isexcluded/unamortized. The counted pilot completes52CLIjobs/2,808queries/5,120ordinarycycles andobserves2,807compiled mmap entries,704 inCLI descendants;its times receive0 price credit. [All prices/decisions](../sqlite-process-agent-20261019/main-intake.csv),[ordinary batch ratios](../sqlite-process-agent-20261019/ordinary-contrasts.csv),[worker API walls](../sqlite-process-agent-20261019/selection-costs.csv),[actual future choices](../sqlite-process-agent-20261019/future.csv). Ordinary rows are128mmap/read/munmap cycles,256syscalls;two measured blocks perworker/copy,not an isolated binding cost. API walls arecooperative idle-boundary requests,not a whole-machine pause. All-eBPF closure,private inner-helper selection andindependent mutable allocators remain unproved. This is a newmeasurement onRT\'s distinct4822d9fa image,not a causal rerun ofWK\'s global aa8331 cohort.\n\n'+end+'\n'
 with locked(ROOT)as phase:
  p=MAIN/'RESULTS.md';text=p.read_text()
  if marker in text:text=text[:text.index(marker)]+text[text.index(end)+len(end):]
  p.write_text(text.rstrip()+'\n\n'+block)
  p=MAIN/'results.csv';existing=list(csv.DictReader(p.open()));fields=list(existing[0]);source='experiments/eval/sqlite-process-agent-20261019/main-intake.csv';existing=[r for r in existing if r['source']!=source]
  for r in rows:existing.append(dict(component='__x64_sys_mmap',application='packaged SQLite process-group deployment '+r['run'],proposal='existing eager scan/unchanged indexed mapping catalogue',gain_percent=r['conservative_gain_percent'],qualifying_wins=r['conservative_five_percent_wins'],matched_samples='32',decision='keep'if r['keep']=='1'else'rollback',future_jobs=r['future_CLI_jobs'],charged_seconds=r['charged_seconds'],projected_credit_seconds=r['projected_credit_seconds'],scope='conservative faster paired native/unchanged/eager reference;future jobs aretwoCLI perpair;native gain '+r['native_gain_percent']+'%;host fees vsseparate guest prices;historical construction unamortized',source=source))
  with p.open('w')as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(existing)
  p=MAIN/'research-questions.csv';rq=list(csv.DictReader(p.open()));fields=list(rq[0])
  for r in rq:
   if r['question']in ['usefulness without hooks','agent evolution']:
    tag=';WK packaged-process deployment:'
    if tag in r['answer']:r['answer']=r['answer'][:r['answer'].index(tag)]
    r['answer']+=';'+statement
  with p.open('w')as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rq)
  p=ROOT/'experiments/wk-whole-kernel/STATUS.md';lines=p.read_text().splitlines();i=next(i for i,l in enumerate(lines)if l.startswith('**Main usefulness:**'));tag=' WK [process deployment]'
  if tag in lines[i]:lines[i]=lines[i][:lines[i].index(tag)]
  lines[i]+=' WK [process deployment](../eval/sqlite-process-agent-20261019/analysis.md):'+str(n)+'/3 priced;native gain'+f'{min(gains):.3f}–{max(gains):.3f}%'+','+str(keeps)+'keeps;'+str(native_pairs)+'future pairs native,costs/5%-wins retained.';p.write_text('\n'.join(lines)+'\n')
  paths=[MAIN/'RESULTS.md',MAIN/'results.csv',MAIN/'research-questions.csv',HERE/'main-intake.csv',Path(__file__),p]
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in paths],note=statement+' Conservative gains/wins/cost gates separate fromnative-only prices;all completed future jobs retained. Host preparation andguest prices explicitly different scopes;no netprofit ornewname claim.')
 print(statement,flush=True)
if __name__=='__main__':main()
