"""Refresh named deltas and emitted closure using existing P9 artifacts only."""
from pathlib import Path
from datetime import datetime,timezone
import csv,gzip,json,sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(Path(__file__).parent))
from runtime.measure.measurement import table
from object_closure import measure,published_rows
from checkpoint_delta import compare

def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/open-image-current.json').read_text());source=Path(state['raw'])
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');name='wk-prefix-'+stamp
 out=ROOT/'docs/history/wk-runs'/name;out.mkdir()
 prior=ROOT/'results/wk-open-image-20261018T032107Z'
 before,_=published_rows(prior)
 result=measure(source,out,4,raw_subdir=Path(name),reuse_from=[prior])
 raw=Path(result['raw']);snapshot=json.loads(gzip.decompress((raw/'input-snapshot.json.gz').read_bytes()))['publication']
 after=[]
 for index in range(snapshot['batch']+1):
  with gzip.open(source/'batches'/f'{index:04d}'/'per-function.jsonl.gz','rt')as f:after.extend(map(json.loads,f))
 with(ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open()as f:busybox={r['function']for r in csv.DictReader(f,delimiter='\t')}
 with(ROOT/'experiments/wk-module-cut/large-members.csv').open()as f:scheduler={r['function']for r in csv.DictReader(f)if r['module']=='kernel/sched'}
 joined,counts,advances=compare(before,after,busybox,scheduler)
 table(out,'comparison-functions',joined);table(out,'comparison-counts',counts);table(out,'admitted-past-class',advances)
 (raw/'comparison-inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(before=before,after=after,busybox=sorted(busybox),scheduler=sorted(scheduler))).encode(),mtime=0))
 (raw/'prefix-reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 (out/'analysis.md').write_text('# Current prefix: actual admission deltas and emitted closure\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. The immutable published '+str(len(after))+'-function prefix is compared by canonical name with the preceding completed full run. Original compile/verifier receipts andexact P9 artifact/recipe pairs are reused;this step makes0 compiler/KVM/link calls. [Counts](comparison-counts.csv),[every name andboth own/load first stops](comparison-functions-01.csv),[admitted past previous classes](admitted-past-class.csv). Both cause andinstruction position are retained;changed recipes are not isolated compiler-rule effects.\n\nThe current emitted graph audit establishes'+str(result['current_emitted_closures'])+' closures ('+str(result['reused_same_receipt_closures'])+' exact receipt reuses/'+str(result['freshly_audited_emitted_closures'])+' fresh LLVM graph readbacks). [Closure counts](counts.csv),[all inspected roots](functions.csv),[first audit stops](audit-stops.csv),[actual missing-body ranking](missing-body-first-stops.csv). This concerns the actual emitted artifact withreal global bodies;source equivalence,independent original-callee admission andlinked-artifact closure remain unproved. The historical eligible-entry withdrawal after P\'s context repair is a separate binding obligation andcannot be repaired by an emitted closure.\n')
 (ROOT/'.build/wk-whole-kernel/prefix-refresh-current.json').write_text(json.dumps(dict(out=str(out),raw=str(raw),result=result)))
 print(json.dumps(dict(out=str(out),result=result,comparisons=counts)),flush=True)

if __name__=='__main__':main()
