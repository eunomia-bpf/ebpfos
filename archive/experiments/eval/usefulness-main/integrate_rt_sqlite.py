"""Intake published packaged-process prices without inventing an agent keep."""
from pathlib import Path
import csv,io,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked
def main():
 data=ROOT/'archive/experiments/rt-live/sqlite-cli-20261019-01-data';rows=list(csv.DictReader((data/'comparisons.csv').open()));intake=[]
 for run in ['priced-1','priced-2']:
  matched={r['uniform']:r for r in rows if r['run']==run};assert set(matched)=={'native','unchanged','eager'}and all(r['matched_blocks']=='32'for r in matched.values())
  best=min(matched.values(),key=lambda r:float(r['uniform_median_ns']));native=matched['native'];intake.append(dict(run=run,native_gain_percent=native['gain_percent'],best_uniform=best['uniform'],best_uniform_gain_percent=best['gain_percent'],native_paired_wins=native['paired_wins'],samples=32,worst_mixed_native_ratio=native['worst_paired_ratio'],worst_mixed_best_uniform_ratio=best['worst_paired_ratio'],new_WK_KVM_calls=0,agent_decision='not measured',source='archive/experiments/rt-live/sqlite-cli-20261019-01-data/comparisons.csv'))
 table(HERE,'rt-packaged-sqlite-intake',intake)
 statement='RT packaged SQLite mixed process-group policies gain **7.799%/8.382% against native** and**7.046%/7.352% against the fastest uniform policy** across two probe-free loads. This is catalogue usefulness,not an agent keep/payback result;worst paired mixed/native reaches7.037×.'
 paragraph='The published [packaged per-process SQLite study](../../../../experiments/rt-live/sqlite-cli-20261019-01-analysis.md) now adds a positive result on an unchanged third-party CLI. '+statement+' Six KVM boots pass1,300 CLI batches/70,200 exact checked queries,192 compatibility checks and12 stdout/database-hash comparisons;the separate counted arm attributes742 compiled real mmap entries,704 inCLI descendants. Both groups share the immutable RAM-backed database andselect atidle boundaries through the public runtime. Native mapping machinery still owns synchronization/lifetimes;independent mutable algorithms,isolated binding price andwhole pause remain unproved. No additional WK execution,new linked name oragent decision iscredited. Its100 fresh-connection indexed batches differ fromWK\'s one-connection serial indexed control,so the positive andnegative cohorts remain separate. [Intake numbers](rt-packaged-sqlite-intake.csv).\n'
 marker='<!-- RT PACKAGED PROCESS SQLITE -->';end='<!-- END RT PACKAGED PROCESS SQLITE -->'
 with locked(ROOT)as phase:
  p=HERE/'RESULTS.md';text=p.read_text()
  if marker in text:text=text[:text.index(marker)]+text[text.index(end)+len(end):]
  first=text.index('\n\n',text.index('\n\n')+2);text=text[:first]+'\n\n'+marker+'\n\n'+paragraph+'\n'+end+text[first:];p.write_text(text)
  p=HERE/'results.csv';old=list(csv.DictReader(p.open()));fields=list(old[0]);old=[r for r in old if r['source']!='archive/experiments/rt-live/sqlite-cli-20261019-01-data/comparisons.csv']
  for r in intake:old.append(dict(component='__x64_sys_mmap',application='unchanged packaged SQLite CLI scan andindexed process groups '+r['run'],proposal='existing eager scan andunchanged lookup catalogue',gain_percent=r['native_gain_percent'],qualifying_wins='',matched_samples='32',decision='catalogue usefulness;agent decision unmeasured',future_jobs='',charged_seconds='',projected_credit_seconds='',scope='below-parity paired wins '+r['native_paired_wins']+'/32;not a5% qualification count;paired co-running process groups;best uniform gain '+r['best_uniform_gain_percent']+'%;RAM immutable;tails retained;no net-profit/independent mutable algorithm claim',source=r['source']))
  with p.open('w')as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(old)
  p=HERE/'research-questions.csv';rq=list(csv.DictReader(p.open()));fields=list(rq[0])
  for r in rq:
   if r['question']=='usefulness without hooks'and'packaged process-group SQLite native gain7.799/8.382%'not in r['answer']:r['answer']+=';packaged process-group SQLite native gain7.799/8.382%,fastest uniform gain7.046/7.352%;agent decision unmeasured';r['limit']+=';separate RT image/cell/connection cohort;losing tails retained;no private inner-helper selection ornet agent profit claim'
  with p.open('w')as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rq)
  p=ROOT/'experiments/wk-whole-kernel/STATUS.md';lines=p.read_text().splitlines();line=next(i for i,l in enumerate(lines)if l.startswith('**Main usefulness:**'));addition=' RT [packaged process groups](../rt-live/sqlite-cli-20261019-01-analysis.md):7.799/8.382% against native,7.046/7.352% against best uniform;no agent decision;losing tails retained.'
  if 'RT [packaged process groups]'not in lines[line]:lines[line]+=addition
  p.write_text('\n'.join(lines)+'\n');paths=[p,HERE/'RESULTS.md',HERE/'results.csv',HERE/'research-questions.csv',HERE/'rt-packaged-sqlite-intake.csv',Path(__file__)]
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in paths],note='WK main usefulness intakes RT published packaged-process SQLite prices:7.799/8.382% against native,7.046/7.352% against fastest uniform. No newWK execution/agentkeep/name;tail7.037x retained,global one-connection negative stays separate.')
 print(statement)
if __name__=='__main__':main()
