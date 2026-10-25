"""Keep matched application, separate-boot baseline and cost scopes distinct."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import table,table_rows


def summarize_prices(directory,prices):
 decisions=table_rows(directory,'decisions');pairs=table_rows(directory,'pairs')
 contrasts=table_rows(directory,'application-contrasts')
 ordinary=table_rows(directory,'ordinary-contrasts');api=table_rows(directory,'selection-costs')
 baselines=[];contexts=[]
 for price in prices:
  run=price['run'];decision=next(r for r in decisions if r['run']==run and r['arm']=='compiled')
  assert decision['blocks']=='32'and decision['future_pairs']=='10000'and decision['errors']=='0'
  candidate=int(decision['candidate_median_ns']);separate=[]
  for cell in ['native','unchanged','eager','per-process','reverse']:
   values=sorted(int(r['makespan_ns'])for r in pairs if r['run']==run and r['arm']=='native'and r['stage']=='qualification'and r['cell']==cell)
   assert len(values)==32
   baseline=values[len(values)//2];gain=100*(1-candidate/baseline);separate.append(gain)
   baselines.append(dict(run=run,native_only_cell_label=cell,native_only_source_version=0,native_only_upper_median_ns=baseline,compiled_mixed_upper_median_ns=candidate,descriptive_gain_percent=gain,samples_per_cell=32,clock='CLOCK_MONOTONIC_RAW',scope='same image/inputs/limits;separate native-only and replacement-enabled boots;all native sham labels retained;not paired causal gain oragent gate;actual source versions checked bycommon KVM reader'))
  native=next(r for r in contrasts if r['run']==run and r['arm']=='compiled'and r['reference']=='native')
  unchanged=[float(r['median_batch_ratio'])for r in ordinary if r['run']==run and r['arm']=='compiled'and r['cell']=='unchanged']
  switches=[float(r['median_ns'])for r in api if r['run']==run and r['arm']=='compiled'and r['kind']=='native-to-compiled request']
  assert len(unchanged)==len(switches)==2
  gain_gate=100*candidate<=95*int(decision['reference_median_ns']);win_gate=int(decision['wins'])>=24
  cost_gate=int(decision['projected_credit_ns'])>int(decision['charged_ns'])
  assert int(decision['keep'])==int(gain_gate and win_gate and cost_gate)
  contexts.append(dict(run=run,matched_native_policy_gain_percent=native['gain_percent'],worst_paired_mixed_native_ratio=native['worst_paired_ratio'],separate_native_only_descriptive_gain_min_percent=min(separate),separate_native_only_descriptive_gain_max_percent=max(separate),conservative_gain_percent=decision['gain_percent'],qualifying_wins=decision['wins'],gain_gate=int(gain_gate),win_gate=int(win_gate),cost_gate=int(cost_gate),keep=decision['keep'],charged_ns=decision['charged_ns'],projected_credit_ns=decision['projected_credit_ns'],qualification_ns=decision['qualification_ns'],unchanged_native_ordinary_median_ratio_min=min(unchanged),unchanged_native_ordinary_median_ratio_max=max(unchanged),ordinary_matched_blocks_per_group=2,ordinary_cycles_per_block=128,ordinary_syscalls_per_block=256,native_to_compiled_API_median_min_ns=min(switches),native_to_compiled_API_median_max_ns=max(switches),application_ordinary_API_clock='CLOCK_MONOTONIC_RAW',host_preparation_clock='CLOCK_MONOTONIC',scope='same predeclared priced copy;ordinary includes mmap/read/munmap;API includes worker command;neither isolates binding orglobal pause;separate boots descriptive only;fees retain failed-attempt/recovery prefix'))
 table(directory,'separate-native-baselines',baselines)
 table(directory,'decision-cost-context',contexts)
 return contexts
