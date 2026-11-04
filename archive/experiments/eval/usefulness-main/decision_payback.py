"""Explain fixed decisions from committed prices; never change a deployment horizon."""
from pathlib import Path
from decimal import Decimal
from fractions import Fraction
import argparse,csv,io,json,math,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent/'decision-payback'
D=Decimal

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--pin',default='origin/main');args=parser.parse_args()
 pin=subprocess.check_output(['git','rev-parse',args.pin],cwd=ROOT,text=True).strip()
 def read(name):
  data=subprocess.check_output(['git','show',pin+':archive/experiments/eval/'+name],cwd=ROOT,text=True)
  return list(csv.DictReader(io.StringIO(data)))
 rows=[]
 def add(application,copy,gain,wins,samples,keep,horizon,unit,charge,credit,source,scope):
  charge,credit=D(charge),D(credit);horizon=int(horizon);wins,samples=int(wins),int(samples);keep=int(keep)
  threshold=math.ceil(D('.75')*samples);gain_ok=D(gain)>=5;wins_ok=wins>=threshold;payback=credit>charge
  assert bool(keep)==(gain_ok and wins_ok and payback),(application,copy,'published decision differs from retained gates')
  minimum=int(charge*horizon//credit)+1 if credit>0 else ''
  if credit>0:
   per=Fraction(credit)/horizon
   assert per*minimum>Fraction(charge) and per*(minimum-1)<=Fraction(charge)
  failed=[]
  if not gain_ok:failed.append('gain')
  if not wins_ok:failed.append('consistency')
  if not payback:failed.append('fixed-horizon payback')
  rows.append(dict(application=application,copy=copy,conservative_gain_percent=str(gain),qualifying_wins=wins,samples=samples,required_wins=threshold,actual_decision='keep'if keep else'rollback',failed_gates=';'.join(failed),fixed_horizon=horizon,horizon_unit=unit,charged_seconds=str(charge),projected_credit_seconds=str(credit),credit_to_charge=str(credit/charge),linear_minimum_horizon=minimum,minimum_to_fixed_horizon=str(D(minimum)/horizon)if minimum else'',source='archive/experiments/eval/'+source,scope=scope))
 mem='agent-evolution-memory-20261018/agent-loop.csv';memory=read(mem)
 for r in memory:
  add('Bounded unlocked libsodium client',r['round'],str(D(r['application_gain'])*100),r['wins'],r['samples'],r['kept'],r['future_jobs'],'jobs',str(D(r['charged_total_ns'])/D(10**9)),str(D(r['projected_credit_ns'])/D(10**9)),mem,'global entry;two source proposals;incremental decision fee;historical costs excluded;unlocked library client')
 for app,name,horizon,unit in [('CPython provided credential client','accounting-python-agent-20261019/application-summary.csv',1024,'jobs'),('Packaged GNU id CLI','group-search-agent-20261019/id-transfer/application-summary.csv',1024,'jobs'),('Packaged Git CLI','git-mmap-agent-20261019/application-summary.csv',256,'jobs')]:
  for r in read(name):
   if not r['boot'].startswith('priced'):continue
   add(app,r['boot'],r['conservative_gain_percent'],r['wins'],r['samples'],r['keep'],horizon,unit,r['charged_seconds'],r['projected_credit_seconds'],name,'within-study matched reference;current charged lower bound;earlier exclusions retained;linear extrapolation only')
 for app,name in [('Packaged SQLite CLI 8scan/100lookup','sqlite-process-agent-20261019/main-intake.csv'),('Packaged SQLite CLI 32scan/100lookup','sqlite-scan-heavy-agent-20261019/main-intake.csv')]:
  for r in read(name):
   add(app,r['run'],r['conservative_gain_percent'],r['conservative_five_percent_wins'],r['samples'],r['keep'],r['future_pairs'],'pairs',r['charged_seconds'],r['projected_credit_seconds'],name,'two actual CLI jobs/pair;matched faster native/unchanged/eager reference;fixed32 blocks;interrupted copies excluded')
 HERE.mkdir(exist_ok=True)
 sys.path[:0]=[str(ROOT),str(ROOT/'tools/eval/whole_image')]
 from runtime.measure.measurement import table
 from publication import locked,submit_locked
 with locked(ROOT)as phase:
  table(HERE,'decisions',rows)
  families=[]
  for app in dict.fromkeys(r['application']for r in rows):
   group=[r for r in rows if r['application']==app];positive=[int(r['linear_minimum_horizon'])for r in group if r['linear_minimum_horizon']!=''];families.append(dict(application=app,priced_decisions=len(group),keeps=sum(r['actual_decision']=='keep'for r in group),gain_failures=sum('gain'in r['failed_gates']for r in group),consistency_failures=sum('consistency'in r['failed_gates']for r in group),payback_failures=sum('fixed-horizon payback'in r['failed_gates']for r in group),fixed_horizon=group[0]['fixed_horizon'],horizon_unit=group[0]['horizon_unit'],linear_minimum_horizon_min=min(positive)if positive else'',linear_minimum_horizon_max=max(positive)if positive else'',decisions_with_no_positive_credit=sum(not D(r['projected_credit_seconds'])for r in group)))
  table(HERE,'families',families)
  study=read('agent-evolution-memory-20261018/study-summary.csv')[0];cumulative=D(study['charged_cumulative_preparation_and_qualification_ns'])/D(10**9);assert cumulative==sum(D(r['charged_total_ns'])/D(10**9)for r in memory)
  last=next(r for r in memory if r['kept']=='1');credit=D(last['projected_credit_ns'])/D(10**9);h=int(last['future_jobs']);minimum=int(cumulative*h//credit)+1
  table(HERE,'memory-cumulative',[dict(cumulative_measured_charge_seconds=str(cumulative),kept_projected_credit_seconds=str(credit),fixed_horizon=h,linear_minimum_horizon_at_kept_rate=minimum,whole_observed_study_wall_seconds=str(D(study['complete_study_wall_through_extract_ns'])/D(10**9)),scope='cumulative charge is sum of both rounds,not an additional fee;whole study wall overlaps these charges;no overall research-net-profit claim')])
  table(HERE,'readback',[dict(source_commit=pin,priced_decisions=len(rows),published_gate_decisions_reproduced=len(rows),positive_credit_integer_bound_checks=sum(D(r['projected_credit_seconds'])>0 for r in rows),zero_credit_rows=sum(not D(r['projected_credit_seconds'])for r in rows),new_compiler_calls=0,new_KVM_calls=0,new_keep_decisions=0,horizons_changed=0)])
  text='# Fixed decision costs and implied payback\n\nThis is arithmetic over committed KVM extracts at `'+pin+'`, not another execution or proposal. [Every decision](decisions.csv) retains its actual gain, consistency gate, charged cost, projected credit and fixed horizon;[families](families.csv) keep jobs and two-CLI pairs separate. All'+str(len(rows))+' original keep/rollback outcomes reproduce. Missing/interrupted primary prices supply no row.\n\n| Application | Measured keeps/decisions | Fixed horizon | Linear minimum horizon at observed positive credit rate |\n|---|---:|---:|---|\n'
  for r in families:
   span=str(r['linear_minimum_horizon_min'])+'–'+str(r['linear_minimum_horizon_max'])if r['linear_minimum_horizon_min']!=''else'no positive measured credit'
   text+='| '+r['application']+' | '+str(r['keeps'])+'/'+str(r['priced_decisions'])+' | '+str(r['fixed_horizon'])+' '+r['horizon_unit']+' | '+span+' |\n'
  text+='\nFor charge C, declared horizon H and projected credit P>0, the smallest integer N satisfying N×P/H>C is floor(C×H/P)+1. [Readback](readback.csv) checks both sides of that strict boundary with exact rational arithmetic. P=0 has no finite positive-rate estimate. This is a constant-rate linear extrapolation from qualification,not an executed future horizon, permission to change a decision, or an estimate of net research profit. Noise, allocation history, amortization exclusions and later costs remain those of each source report. Gain and consistency can still fail independently even if this extrapolated cost boundary were reached.\n\nThe bounded memory result keeps its second proposal for 5,000 actual jobs on 14.697s incremental charge and 32.008s projected credit. [Cumulative context](memory-cumulative.csv) is'+str(cumulative)+'s for both rounds together, not an extra bootstrap fee to add again; its implied horizon at the kept rate is'+str(minimum)+' jobs. The 1377.017s whole observed study wall overlaps these charges and is not repaid by the declared horizon. Global native-entry replacement, explicitly unlocked library buffers and private-helper/process-selection limits remain. The broader matched-cost/per-process acceptance stays open.\n\nSource paths ineach CSV row lead to the original analyses and real KVM studies; their raw-retirement notices remain authoritative. Some historical raw is already deleted after pushed extracts. This reader uses only committed small CSVs, starts no compiler or KVM, and adds zero source proposals, linked names or keep decisions.\n'
  (HERE/'analysis.md').write_text(text)
  submit_locked(ROOT,phase,[Path(__file__),HERE/'analysis.md',*HERE.glob('*.csv')],note=f'WK fixed-decision payback synthesis:{len(rows)} published decisions reproduce,integer strict payback bounds checked;0newcompiler/KVM/keeps orchanged horizons. Cumulative memory fee isboth-round sum,not additional charge;historical/raw andprivate-helper limits retained.')
 print(json.dumps(dict(pin=pin,decisions=len(rows),families=families)),flush=True)

if __name__=='__main__':main()
