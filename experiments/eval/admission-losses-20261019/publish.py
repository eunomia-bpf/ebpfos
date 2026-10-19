"""Publish the measured loss readback and committed cost intake as owned edits."""
from pathlib import Path
import csv,difflib,json,subprocess,sys

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'experiments/wk-whole-kernel')]
from publication import locked,submit_locked
from owned_rows import publish,replace_row

def main():
 costs=ROOT/'experiments/eval/usefulness-main';patches={};updates={}
 def owned(path,transform):
  relative=str(path.relative_to(ROOT));base=subprocess.check_output(['git','show','HEAD:'+relative],cwd=ROOT).decode();new=transform(base)
  patches[relative]=''.join(difflib.unified_diff(base.splitlines(True),new.splitlines(True),fromfile='a/'+relative,tofile='b/'+relative)).encode();updates[path]=transform(path.read_text())
 label='WK BROAD COST INTAKE';a='<!-- '+label+' -->';b='<!-- END '+label+' -->';current=(costs/'RESULTS.md').read_text();section=current.split(a,1)[1].split(b,1)[0]
 def replace_cost(text):
  before,rest=text.split(a,1);_,after=rest.split(b,1);return before+a+section+b+after
 owned(costs/'RESULTS.md',replace_cost)
 logical='\n\nThe [October19 inode-loss readback andscoped recovery](../../experiments/eval/admission-losses-20261019/analysis.md) compare identical original IR hashes withchanged emitted root interfaces:inode/cap/extra-memory becomes idmap/inode/cap,andunused-address/inode/extra-memory becomes unused-address/idmap/inode. Actual ELF BTF andwrapper states retain the difference between a kernel-global pointer andbounded fixture memory;the pinned epoch stops beforebody checks. V’s later exact-object replay separates the[candidate-cache context](duplicate-native-btf-record-contracts.md),andits shared compiler rechecks complete numeric use graphs before selecting the existing address-word ABI. Both scoped candidates admit;768 capable calls witness one,privileged remains unwitnessed. Stronger declaration contracts andmemory consumers keep their obligations. This adds0whole-image names anddoesnot backfill the fixed full epoch orjustify reusing admission bysource name alone.\n'
 canonical='\n\nThe [October19 inode metadata readback](../../experiments/eval/admission-losses-20261019/host-refusals.csv) repeats an input-path assumption:it asks for kernel-build/vmlinux.btf,butthe measured runner’s image_btf() selects kernel-build/vmlinux. The absent-file host parse stops before any guest;the failed reader andexception summary remain under results/wk-open-image-20261019T194106Z/idmap-entry-loss-readback/,whilefull initial stderr wasnot retained. Reading the actual pipeline-selected ELF repairs only metadata inspection;the image isborrowed directly,with0canonical copies/compiler/KVM calls. Do not infer BTF corruption oradmission failure froman invented filename.\n'
 def unique_append(text,marker,paragraph):
  if marker in text:
   i=text.index(marker);j=text.find('\n\n',i);j=len(text)if j<0 else j
   result=text[:i]+paragraph.strip()+text[j:]
   return result if result.endswith('\n')else result+'\n'
  return text.rstrip()+paragraph
 owned(ROOT/'docs/lessons/typed-import-needs-logical-source-prototype.md',lambda s:unique_append(s,'The [October19 inode-loss readback',logical))
 owned(ROOT/'docs/lessons/canonical-inputs-tmp.md',lambda s:unique_append(s,'The [October19 inode metadata readback',canonical))
 row='| WK | Codex (gpt-6.1-sol) | Sole P9 census andfive research questions continue;final fixed SQLite copy runs. First scan-heavy pair8.142% matched native-policy benefit,24/32 wins;rollback on2434.292s charge/119.271s credit;10000 future pairs native. | [Inode losses/scoped recovery](../experiments/eval/admission-losses-20261019/analysis.md):actual changed interfaces andwrapperPC25 stops retained;V exact-object scope recovers2/2 with768 capable calls,privilegedunwitnessed. Both names already linked;0newnames,full pinned epoch unchanged. Collector folds witness281→282. Published U costs219/279 body,223sampled/229active;input weightings/all workload reversals retained. [STATUS](../experiments/wk-whole-kernel/STATUS.md) preserves named gains/losses/owners andclosure limits. Removed287203328 inactive staging path bytes after48exact pushed extracts;actual scripts compressed,4binary copies match retained inputs. Binding/pause,private helpers,mutable algorithms andbroader PoC8 remain open. |'
 rows={'docs/implementation.md':('| WK |',row)}
 with locked(ROOT)as phase:
  for path,text in updates.items():path.write_text(text)
  todo=ROOT/'docs/implementation.md';todo.write_bytes(replace_row(todo.read_bytes(),rows['docs/implementation.md'][0],row))
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';lines=status.read_text().splitlines();line='**Admission losses:** pinned epoch retains2 inode wrapperPC25 stops(V/P). [V’s exact-object scoped recovery](../eval/admission-losses-20261019/analysis.md):2/2 admit,768 capable calls;privilegedunwitnessed. Both names already linked,0newnames;no backfilled full-epoch recovery.'
  existing=next((i for i,x in enumerate(lines)if x.startswith('**Admission losses:**')),None)
  if existing is not None:lines[existing]=line
  else:
   index=next(i for i,x in enumerate(lines)if x.startswith('**BusyBox:**'));lines[index:index]=[line,'']
  lines=[x.replace('Two active builds:census/SQLite,each<3GB;canonical assets borrowed.','Two active builds:census/SQLite,each<3GB;inactive staging retired287203328 path bytes after48pushed extracts;canonical assets borrowed.')for x in lines];status.write_text('\n'.join(lines)+'\n')
  paths=[*HERE.glob('*.csv'),*HERE.glob('*.md'),*HERE.glob('*.py'),costs/'intake_costs.py',costs/'overhead-intake.csv',costs/'overhead-intake-readback.csv',costs/'research-questions.csv',status]
  submit_locked(ROOT,phase,paths,note='WK two inode admission losses read back from4actual P9-loaded objects/savedKVM verdicts:both compile,changed root interfaces,wrapperPC25 beforebody checks;RT-batch-38 links retained,0newcompiler/KVM/links. U published cost intake219/279,all source-specific input weights/reversals retained;3fixed outputs replay andpreserve application blocks. Removed287203328 inactive SQLite staging path bytes after48pushed extracts;4binary comparisons/9compressed scripts;activefinalcopy untouched. Existing source-interface/input-path lessons updated.')
 commit=publish(ROOT,[str(p.relative_to(ROOT))for p in paths],rows,'WK current losses andRQ2 prices:source hashes same,emitted contracts differ;not body rejections orobserved live unlinks. Published U219/279 prices kept descriptive. Inactive staging cleanup recorded;final application copy/census continue. Shared main/TODO/lessons useonlyowned block/row/appends.',patch_edits=patches,coalesce_pending=True)
 (ROOT/'.build/wk-whole-kernel/idmap-loss-publication.json').write_text(json.dumps(dict(commit=commit)));print(commit,flush=True)

if __name__=='__main__':main()
