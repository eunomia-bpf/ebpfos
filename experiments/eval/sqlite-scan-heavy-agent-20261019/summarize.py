"""Summarize completed fixed-population pairs without treating pilots as prices."""
from pathlib import Path
import gzip,json,statistics,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'tools/eval/whole_image')]
from runtime.measure.measurement import table,table_rows
from publication import locked,submit_locked
from price_context import summarize_prices
STATE=ROOT/'.build/wk-whole-kernel/sqlite-scan-heavy-agent-current.json'

def main():
 s=json.loads(STATE.read_text());raw=Path(s['raw']);decisions=table_rows(HERE,'decisions');contrasts=table_rows(HERE,'application-contrasts');prices=[]
 for d in decisions:
  if d['arm']!='compiled'or not d['run'].startswith('priced'):continue
  own=[r for r in contrasts if r['run']==d['run']and r['arm']=='compiled'];assert len(own)==3
  native=next(r for r in own if r['reference']=='native');best=min(own,key=lambda r:int(r['reference_upper_median_ns']))
  prices.append(dict(run=d['run'],native_gain_percent=native['gain_percent'],best_uniform=best['reference'],best_uniform_gain_percent=best['gain_percent'],conservative_gain_percent=d['gain_percent'],conservative_five_percent_wins=d['wins'],samples=d['blocks'],keep=d['keep'],future_pairs=d['future_pairs'],future_CLI_jobs=2*int(d['future_pairs']),charged_seconds=int(d['charged_ns'])/1e9,projected_credit_seconds=int(d['projected_credit_ns'])/1e9))
 table(HERE,'main-intake',prices,['run','native_gain_percent','best_uniform','best_uniform_gain_percent','conservative_gain_percent','conservative_five_percent_wins','samples','keep','future_pairs','future_CLI_jobs','charged_seconds','projected_credit_seconds'])
 if prices:summarize_prices(HERE,prices)
 attempts=table_rows(HERE,'attempts');futures=[r for r in table_rows(HERE,'future')if r['arm']=='compiled'and r['run'].startswith('priced')]
 accounted_runs={r['run']for r in attempts}
 unpaired_exports=sum(len(list((raw/name).glob('*-output.tar.gz')))for name in ['priced-1','priced-2','priced-3']if name not in accounted_runs)
 full_boots=sum(int(r['KVM_boots'])for r in attempts)+2+unpaired_exports
 table(HERE,'progress',[dict(stage='available fixed copies complete'if len(prices)==3-len(s.get('interrupted_primary',[])) else s['phase'],completed_or_interrupted_KVM_boots=full_boots,unpaired_guest_exports=unpaired_exports,eligible_runtime_boots=sum(int(r['KVM_boots'])for r in attempts if r['rc']=='0'),interrupted_primary_pairs=len(s.get('interrupted_primary',[])),auxiliary_native_compatibility_boots=2,auxiliary_failed_boots=1,completed_priced_pairs=len(prices),keeps=sum(int(r['keep'])for r in prices),actual_future_selected_pairs=sum(int(r['selected_pairs'])for r in futures),actual_future_native_pairs=sum(int(r['native_pairs'])for r in futures),new_source_graphs=0,new_source_function_targets=0,new_linked_names=0)])
 prefix=s.get('charged_preparation_ns');costs=[dict(stage='whole current prefix before primary pricing',wall_ns=prefix if prefix is not None else'',clock='CLOCK_MONOTONIC',scope='one complete elapsed prefix; includes current authoring/failed controls/counting; not added again to full study wall')]
 for r in attempts:costs.append(dict(stage=r['run']+(' complete runtime pair/transport'if r['rc']=='0'else' incomplete/refused runtime attempt'),wall_ns=r['host_wall_ns'],clock='CLOCK_MONOTONIC',scope='full pair includes qualification/future/transport; counted prefix overlaps charged prefix; not isolated pause'if r['host_wall_ns']else'no process exit or exact runtime wall observed; elapsed lost-attempt/recovery already charged in whole prefix'))
 table(HERE,'study-costs',costs)
 body='\n<!-- SCAN HEAVY SUMMARY -->\n'
 body+=f'Completed probe-free pairs: **{len(prices)}/3**. [Actual decisions](main-intake.csv), [all default/control attempts](setup-refusals.csv), [all query totals](functional.csv), [ordinary loops](ordinary-contrasts.csv), [worker API walls](selection-costs.csv), [future choices](future.csv). Completed or interrupted KVM boots: {full_boots}, including two native-default compatibility boots (one failed), {unpaired_exports} unpaired guest exports and {len(s.get("interrupted_primary",[]))} interrupted primary copies without exit/output receipts. Still-running guests are excluded; pilots, unpaired arms and interruptions are not primary prices.\n'
 for r in prices:body+=f'\n{r["run"]}: native benefit {float(r["native_gain_percent"]):.3f}%, best-uniform benefit {float(r["best_uniform_gain_percent"]):.3f}%, {r["conservative_five_percent_wins"]}/32 qualifying wins; '+('keep'if r['keep']=='1'else'rollback')+f'; charge {r["charged_seconds"]:.3f}s / projected credit {r["projected_credit_seconds"]:.3f}s.\n'
 body+='\n[Each price and cost scope](decision-cost-context.csv) keeps matched native-policy gain, conservative decision gates, worst paired tail, ordinary unchanged/native loops andcomplete worker API prices separate. [Every separate-native baseline](separate-native-baselines.csv) retains allfive native-only sham labels for each completed copy;cross-boot differences aredescriptive,not matched causal gains orreplacement decision gates. The 32-scan cohort is separate from the historical eight-scan population. No new source proposal, target or linked name is counted. Complete paired application wall, ordinary 128-cycle mmap/read/munmap loops and cooperative APIs retain separate CLOCK_MONOTONIC_RAW scopes; isolated binding/pause, private inner-helper selection, independent mutable algorithms and net research profit remain unproved.\n<!-- END SCAN HEAVY SUMMARY -->\n'
 with locked(ROOT)as phase:
  p=HERE/'analysis.md';text=p.read_text();a='<!-- SCAN HEAVY SUMMARY -->';b='<!-- END SCAN HEAVY SUMMARY -->'
  if a in text:before,rest=text.split(a,1);_,after=rest.split(b,1);text=before.rstrip()+body+after
  else:text+=body
  p.write_text(text)
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';lines=status.read_text().splitlines()
  stopped=s.get('rc')==1
  summary=f'**Latest application proposal:** [32scan/100lookup SQLite](../eval/sqlite-scan-heavy-agent-20261019/analysis.md): {len(prices)}/3 priced copies complete;{len(s.get("interrupted_primary",[]))} interrupted/unpriced. Counted pair passes. '+('Current attempt stopped;failure retained.'if stopped else'Untouched fixed copies remain under the durable owner.')
  if prices:
   gains=[float(r['native_gain_percent'])for r in prices];fees=[float(r['charged_seconds'])for r in prices];credits=[float(r['projected_credit_seconds'])for r in prices]
   summary+=f' Matched native-policy benefit {min(gains):.3f}–{max(gains):.3f}%;keeps '+str(sum(int(r['keep'])for r in prices))+'/'+str(len(prices))+f';charge {min(fees):.3f}–{max(fees):.3f}s/credit {min(credits):.3f}–{max(credits):.3f}s.'
  else:summary+=' No price gain claimed.'
  summary+=' Whole failed-attempt/recovery prefix charged;32blocks/10000futurepairs fixed,0newtargets/names.'
  for i,line in enumerate(lines):
   if line.startswith('**Latest application proposal:**'):lines[i]=summary
  status.write_text('\n'.join(lines)+'\n')
  submit_locked(ROOT,phase,[p,status,*HERE.rglob('*.csv'),Path(__file__),HERE/'drive.py',HERE/'price_context.py'],note=f'WK32/100 SQLite exported prefix:{len(prices)}/3 primary pairs,{full_boots} total KVM including two auxiliary native boots/one failure; all fixed prices/futures/ordinary/API scopes retained;0newsource graphs/targets/names.')
 print(json.dumps(dict(priced_pairs=len(prices),actual_KVM_boots=full_boots)),flush=True)

if __name__=='__main__':main()
