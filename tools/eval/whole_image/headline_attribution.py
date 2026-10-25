"""Freeze the coordinator's observed headline drop and subsequent checked gains."""
from pathlib import Path
from collections import Counter
import csv, gzip, io, json, subprocess, sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(Path(__file__).parent))
from runtime.measure.measurement import table
from headline_changes import published_snapshot, recent_changes, differences, signature


def report(raw,out):
    data=json.loads(gzip.decompress((raw/'inputs.json.gz').read_bytes()))
    snapshots=data['snapshots']
    latest=snapshots[0]
    result=recent_changes(latest['ledger'],latest['sources'],data['withdrawals'],snapshots,limit=3)
    changes=differences(snapshots[-1],latest,data['withdrawals'])
    old,new=signature(snapshots[-1]),signature(latest)
    counts=Counter((r['metric'],r['change'])for r in changes)
    summary=dict(before_linked=len(old[0]),after_linked=len(new[0]),
        linked_gained=counts['linked','gained'],linked_lost=counts['linked','lost'],
        before_witnessed=len(old[1]),after_witnessed=len(new[1]),
        witnesses_gained=counts['witnessed','gained'],witnesses_lost=counts['witnessed','lost'],
        new_compiler_calls=0,new_KVM_calls=0)
    for name,rows in [('rounds',result['rounds']),('changes',result['events']),
                      ('loss-causes',result['losses']),('coordinator-comparison',[summary]),
                      ('coordinator-named-changes',changes)]:
        table(out,name,rows)
    return summary


def main():
    replay=len(sys.argv)==3
    if replay:
        raw,out=map(Path,sys.argv[1:])
    else:
        state=json.loads((ROOT/'.build/wk-whole-kernel/open-image-current.json').read_text())
        raw=ROOT/state['raw']/'headline-withdrawal-20261019'
        out=ROOT/'experiments/wk-whole-kernel/linked-coverage/withdrawal-20261018'
        raw.mkdir(exist_ok=True)
        snapshots=[published_snapshot(str(ROOT),r)for r in ['fdcf6003f','0d3219f67','825bcd7dc','02c936ace']]
        content=subprocess.check_output(['git','show','fdcf6003f:experiments/wk-whole-kernel/linked-coverage/context-receipts-withheld.csv'],cwd=ROOT)
        withdrawals=list(csv.DictReader(io.StringIO(content.decode())))
        (raw/'inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(snapshots=snapshots,withdrawals=withdrawals)).encode(),mtime=0))
    out.mkdir(parents=True,exist_ok=True)
    summary=report(raw,out)
    if not replay:
        (raw/'reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
        (raw/'headline_changes.py.gz').write_bytes(gzip.compress(Path(__file__).with_name('headline_changes.py').read_bytes(),mtime=0))
        (raw/'measurement.py.gz').write_bytes(gzip.compress((ROOT/'runtime/measure/measurement.py').read_bytes(),mtime=0))
        (out/'analysis.md').write_text('''# The headline withdrawal and subsequent gains

Raw: `'''+str(raw.relative_to(ROOT))+'''/`. This reconciles actual published named ledgers, not a new KVM experiment. [Round-by-round counts](rounds.csv), [every link/witness gain and loss](changes.csv), [loss causes and responsible lanes](loss-causes.csv).

The coordinator observed3,568 linked/271 witnessed. U adds two links and one witness (`__ns_common_init`, `put_pipe_info`), while WK's real VMA caller composition adds two links/two witnesses:3,572/274. P/SC's stronger entry-context check then makes79 historical source receipts across46 names ineligible; WK recounts3,526/260. The46 link losses and14 witness losses are **eligibility recounts after a check**, not newly executed native unlinks or46 new verifier failures. Each lost name retains its exact earlier source IDs, contract-check source and P/SC owner; WK owns the accounting. The [fresh body/entry replay](../../context-readmission/wk-context-readmission-20261018T230626Z/analysis.md) recovers zero entries, despite12 own-body/11 complete admissions among22 compiled bodies.

P's [scalar-record ABI step](../../../p-asm-files/record-results-20261018/analysis.md) subsequently adds ten checked links and no witnesses:3,536/260. All ten names appear in the source run; this is binding evidence, not their execution or per-call cost. The [coordinator-to-current comparison](coordinator-comparison.csv) therefore gains14/loses46 links and gains3/loses14 witnesses, net−32/−11. [Every name in that comparison](coordinator-named-changes.csv). No stale-image loss is inferred from a differing compiler recipe.

The live STATUS shows gains/losses against the last distinct published named set, including zero-net membership changes. Identical reporting refreshes do not erase the last transition. Recent losses retain their reason and owner next to the headline; the persistent context-withdrawal count remains separate. A reporting message had repeated3,526 after the pushed STATUS already included P's ten additions; the published ledger and named transition now drive the displayed value. This corrects the report, not an execution result. Canonical IR/BTF/images are not copied; limits remain unchanged.
''')
    print(json.dumps(summary),flush=True)


if __name__=='__main__':
    main()
