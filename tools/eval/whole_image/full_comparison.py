"""Compare the completed epoch, without rerunning compilation or verification."""
from pathlib import Path
from collections import Counter
import gzip,json,sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(Path(__file__).parent))
from runtime.measure.measurement import table
from object_closure import published_rows
from checkpoint_delta import compare,first_stop
from report import owner

def main():
 replay=len(sys.argv)==3
 if replay:raw,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
 else:
  state=json.loads((ROOT/'.build/wk-whole-kernel/prefix-refresh-current.json').read_text());raw=Path(state['raw']);out=Path(state['out'])
 snapshot=raw/'full-comparison-inputs.json.gz'
 if snapshot.exists():data=json.loads(gzip.decompress(snapshot.read_bytes()))
 else:
  current=ROOT/'results/wk-open-image-20261018T152115Z';after,published=published_rows(current)
  assert published['counts']['pending']==0 and len(after)==20965
  data=json.loads(gzip.decompress((raw/'comparison-inputs.json.gz').read_bytes()));data['after']=after
  snapshot.write_bytes(gzip.compress(json.dumps(data).encode(),mtime=0))
 joined,counts,advances=compare(data['before'],data['after'],set(data['busybox']),set(data['scheduler']))
 for name,rows in [('full-comparison-functions',joined),('full-comparison-counts',counts),('full-admitted-past-class',advances)]:table(out,name,rows)
 causes=Counter();assembly=Counter()
 for row in data['after']:
  cause=first_stop(row,'complete')
  if not cause:continue
  if cause.startswith(('assembly:','assembly_abi:','assembly_decode:')):assembly[cause]+=1;cause='assembly: inline asm'
  causes[cause]+=1
 table(out,'full-complete-first-causes',[dict(cause=c,functions=causes[c],owner=owner(c,[]))for c in sorted(set(causes)|{'assembly: inline asm','codegen: unimplemented opcode','dependency not compiled'},key=lambda c:(-causes[c],c))])
 table(out,'full-inline-asm-breakdown',[dict(cause=c,functions=n)for c,n in assembly.most_common()])
 if replay:return
 p=out/'analysis.md';text=p.read_text().split('\n## Completed epoch comparison')[0]
 text+='\n## Completed epoch comparison\n\nThe epoch now completes all20,965 originals:11,247 compiled/4,672 own-body admissions/4,594 complete loads. [Matched complete-epoch counts](full-comparison-counts.csv),[every first stop andinstruction position](full-comparison-functions-01.csv),[admission crossings](full-admitted-past-class.csv),[ranked normalized causes](full-complete-first-causes.csv). Own-body admissions gain99/lose0;complete loads gain100/lose0. These are different compiler recipes onthe same census image,not one isolated rule effect. BusyBox hasall1,012 names measured:775 compiled/191 own/189 complete;7 own/7 load gains,0 body losses,30 cause changes and12 position changes. Scheduler retains646 compiled andgains7 own/7 complete admissions (332→339),all logic/no trace wrappers. Entry eligibility tightening remains separate. The emitted-closure counts above describe their explicitly frozen20,736-name prefix;the sole supervisor completes the final closure audit without another compiler or KVM run.\n'
 p.write_text(text);(raw/'full-comparison-reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 print(json.dumps(counts),flush=True)

if __name__=='__main__':main()
