#!/usr/bin/env python3
"""Compare the retained fixed checkpoint and independently replay every zero proof."""
from pathlib import Path
import csv,gzip,json,sys
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));import hint_triage as t
raw=ROOT/'results/wk-null-adapter-repair-20261018T043943Z'
current=ROOT/'docs/history/wk-runs/wk-open-image-20261018T032107Z-hint-triage';out=Path(__file__).resolve().parent
old={r['function']:r for p in sorted((raw/'before-hint-triage').glob('functions-*.csv.gz'))for r in csv.DictReader(gzip.open(p,'rt'))}
new={r['function']:r for p in sorted(current.glob('functions-*.csv'))for r in csv.DictReader(p.open())}
assert old.keys()<=new.keys();changes=[];needs=defaultdict(list)
for n,b in old.items():
 a=new[n]
 for k in ['saved_stop','own_body_verdict','own_instruction','load_instruction']:assert a[k]==b[k],(n,k)
 if a['group']!=b['group']:
  assert b['group']=='hint-able'and a['group']=='not hint-able'and a['producer_kind']=='literal_null'
  needs[int(a['batch'])].append(int(a['id']));changes.append(a)
for batch,ids in needs.items():
 logs=t.producer_logs(ROOT/'results/wk-open-image-20261018T032107Z/batches'/f'{batch:04d}',tuple(ids))
 for r in changes:
  if int(r['batch'])!=batch:continue
  log,source=logs[int(r['id'])];proof=t.null_argument(r['saved_stop'],log);assert proof
  for k,v in proof.items():assert str(v)==r[k],(r['function'],k)
for r in changes:r.update(before_group='hint-able',after_group='not hint-able',only_this_group_proven='unmeasured',new_KVM_calls=0)
snap=next(csv.DictReader(gzip.open(raw/'before-hint-triage/snapshot.csv.gz','rt')))
values=dict(through_batch=snap['through_batch'],measured=snap['completed'],compiled=snap['compiled'],unverified=len(old),saved_stops_reclassified=len(changes),hint_able_before=snap['hint_able'],hint_able_after=int(snap['hint_able'])-len(changes),not_hint_able_before=snap['not_hint_able'],not_hint_able_after=int(snap['not_hint_able'])+len(changes),unknown=snap['unknown'],conditional_additional_ceiling_before=snap['hint_ceiling'],conditional_additional_ceiling_after=int(snap['hint_ceiling'])-len(changes),verdict_changes=0,PC_changes=0,new_KVM_calls=0)
t.write(out/'counts.csv',[dict(metric=k,value=v)for k,v in values.items()]);t.write(out/'functions.csv',changes)
c=Counter(r['producer_native_call'].split('#')[0]for r in changes)
t.write(out/'native-breakdown.csv',[dict(native_call=n,functions=v)for n,v in c.most_common()])
(out/'analysis.md').write_text(f'''# Literal NULL is a binding failure, not a missing non-NULL hint

At fixed published batch{snap['through_batch']} ({snap['completed']} measured,{snap['compiled']} compiled), **{len(changes)} of{len(old)} unverified originals move hint-able→not hint-able**, owner P/WK. Hint-able{snap['hint_able']}→{values['hint_able_after']},not hint-able{snap['not_hint_able']}→{values['not_hint_able_after']},unknown{snap['unknown']} unchanged. The optimistic additional hint ceiling becomes{values['hint_able_after']} instead of{snap['hint_ceiling']};it remains conditional on true,proved facts and no later barrier. Guaranteed gain and proven exclusive-blocker counts remain unmeasured. [Counts](counts.csv),[every changed row](functions.csv),[native targets as breakdown only](native-breakdown.csv).

Each saved verbose trace ends at a real named native call and its trusted argument's last executed write is an immediate zero,with matching register state and no intervening write or call. A non-NULL hint would be false. This requires binding/ABI/code repair rather than asserting the fact. The reader refuses prototype listings,unknown incoming values,overwritten registers,intervening calls and unnamed BPF calls. All{len(changes)} producer proofs independently replay from their exact saved verifier logs;all{len(old)} original stops,PCs and own verdicts match before and after. Nine host triage controls pass. No compiler,verifier,link flag or KVM execution changes in this readback.

The full [census classification](../wk-open-image-20261018T032107Z-hint-triage/analysis.md) continues to partition every compiled/unverified original,rank cause alone within each group and publish top-ten causes and owners. Its totals include later batches and therefore differ from this fixed checkpoint. The [scoped compiler repair](../../../../experiments/wk-whole-kernel/null-adapter-repair/analysis.md) handles an observed subset:three cpu_util callers recover through existing checked NULL adapters;that does not establish a repair for all{len(changes)}.

Raw source:`results/wk-open-image-20261018T032107Z/batches/NNNN/kvm/*.tar.gz`;all exact member paths are in functions.csv. The compressed before-classification snapshot is under `results/wk-null-adapter-repair-20261018T043943Z/before-hint-triage/`. No canonical inputs are copied. This reader is retained next to the CSVs.
''')
print(json.dumps(dict(changes=len(changes),native_breakdown=c)))
