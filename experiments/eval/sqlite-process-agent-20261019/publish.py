"""Publish this measured step with the current queued census and owned hunks."""
from pathlib import Path
import difflib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measurement import table
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from owned_rows import publish,replace_row
from publication import locked
def patch_lesson(name,paragraph):
 base=subprocess.check_output(['git','show','HEAD:'+name],cwd=ROOT).decode()
 if paragraph in base:return None
 updated=base.replace('\n\n','\n\n'+paragraph+'\n\n',1)
 oldid=subprocess.check_output(['git','hash-object','--stdin'],cwd=ROOT,input=base.encode()).decode().strip();newid=subprocess.check_output(['git','hash-object','-w','--stdin'],cwd=ROOT,input=updated.encode()).decode().strip()
 path=ROOT/name;working=path.read_text()
 if paragraph not in working:path.write_text(working.replace('\n\n','\n\n'+paragraph+'\n\n',1))
 return('diff --git a/'+name+' b/'+name+'\nindex '+oldid+'..'+newid+' 100644\n'+''.join(difflib.unified_diff(base.splitlines(keepends=True),updated.splitlines(keepends=True),fromfile='a/'+name,tofile='b/'+name))).encode()
def main():
 table(HERE,'publication-controls',[dict(control='owned publisher actual local Git suite',tests=8,result='pass;includes checked census coalescing,foreign hunk preservation andstale-data refusal',new_KVM_calls=0)])
 patches={};paragraphs={
 'docs/lessons/frozen-compiler-header-layout.md':'The [October19 packaged-process deployment](../../experiments/eval/sqlite-process-agent-20261019/analysis.md) repeats an incomplete relative include graph:its copied task_views.h requires function_views.h. The preserved host build stops before any KVM. Restoring that actual committed header closes this setup dependency;the public manager shape check andall source/native contracts remain. The measured repair wall ischarged before the deployment decision,not counted as a source verifier refusal. [Setup outcomes](../../experiments/eval/sqlite-process-agent-20261019/setup-refusals.csv).',
 'docs/lessons/frozen-tool-shared-library-drift.md':'The [October19 packaged-process harness](../../experiments/eval/sqlite-process-agent-20261019/analysis.md) adds a dynamic executable beside previously static controllers. Its libelf requires libzstd.so.1. Two real KVM pilot pairs fail before application main;staging that library atguest root alone still fails lookup. The existing explicit /ld.so --library-path / pattern starts the identical harness inboth arms,andthe corrected counted pair passes. Retain indirect runtime dependencies andthe actual loader search path;failed starts supply0 application/price credit andtheir real walls remain charged. [Actual refusals](../../experiments/eval/sqlite-process-agent-20261019/setup-refusals.csv).',
 'docs/lessons/shared-checkout-commits.md':'The [October19 deployment publication controls](../../experiments/eval/sqlite-process-agent-20261019/publication-controls.csv) catch a consequence ofreserving an owned-document phase:the document could publish while every queued census/headline table waited another30minutes. Opt-in coalescing takes the already explicit,digest-checked queue underthat same phase lock. Shared documents still publish onlyowned hunks;declared whole-file owners such as WK STATUS maypublish their complete current page with its tables. All8 real local-Git controls pass,including foreign staged/working preservation andstale queued-data refusal before commit. No publication-rate increase orcompiler/KVM restart isneeded.'}
 with locked(ROOT):
  for path,paragraph in paragraphs.items():
   patch=patch_lesson(path,paragraph)
   if patch:patches[path]=patch
  edits={}
  def owned(path,prefix,row):
   p=ROOT/path;p.write_bytes(replace_row(p.read_bytes(),prefix,row));edits[path]=(prefix,row)
  path='docs/implementation.md';row=next(l for l in(ROOT/path).read_text().splitlines()if l.startswith('| WK |')).split('|')
  row[3]=' Sole whole-image census/P9 continues;named in-place headline,gained/lost andowners in STATUS. Main bounded memory agent loop35.817%/keep5000;RT packaged SQLite mixed process groups7.799/8.382% against native,7.046/7.352% against best uniform,not anagent decision. WK nowruns the fixed per-process deployment loop:32blocks,5%/24wins,10000actual future pairs,three replicas. Corrected counted pilot passes;priced results pending. Private inner-helper selection andisolated binding/pause remain open. '
  row[4]=' [STATUS](../experiments/wk-whole-kernel/STATUS.md),[main five questions/results](../experiments/eval/usefulness-main/RESULTS.md),[current deployment/CSVs](../experiments/eval/sqlite-process-agent-20261019/analysis.md). '
  owned(path,'| WK |','|'.join(row))
  path='docs/acceptance-pocs.md';row=next(l for l in(ROOT/path).read_text().splitlines()if l.startswith('| 8 |')).split('|')
  row[5]=' Bounded global memory loop35.817%/48wins,kept5000;bootstrap remains unamortized. Separate packaged per-process SQLite catalogue gains7.799/8.382% against native and7.046/7.352% against fastest uniform,with losing tails;not an agent keep. WK deployment nowruns32blocks/10000future pairs/three replicas after a successful counted pilot;primary decisions pending. '
  row[6]=' [Main usefulness/costs](../experiments/eval/usefulness-main/RESULTS.md),[deployment](../experiments/eval/sqlite-process-agent-20261019/analysis.md),[RT packaged result](../experiments/rt-live/sqlite-cli-20261019-01-analysis.md). Shared immutable database/native mapping backend;no new source target/name. All failed pilots charged;application/ordinary/API costs separate. Private inner-helper task selection,independent mutable algorithms andisolated binding/pause remain open. '
  owned(path,'| 8 |','|'.join(row))
 paths=[str(p.relative_to(ROOT))for p in HERE.rglob('*')if p.is_file()and'__pycache__'not in p.parts]
 paths+=['experiments/wk-whole-kernel/owned_rows.py','experiments/wk-whole-kernel/test_owned_rows.py','experiments/eval/usefulness-main/integrate_rt_sqlite.py']
 commit=publish(ROOT,paths,edits,'WK starts the complete per-process packaged-CLI deployment loop using the common runtime andreal source-derived mmap graphs;corrected counted pilot passes52CLIjobs/2808queries/5120ordinarycycles. Two refused pilot pairs receive0 application credit;allknown current setup/pilot walls charged before3fixed32block/10000future-pair prices. RTpublished packaged per-process positive intaken separately,not an agentkeep. Minimal generic publisher coalescing removes observed census/headline publication delay;8actual localGitcontrols preserveforeignhunks/refusestalequeue. Canonical IR/BTF/images notcopied;one retired distinct3MB derivedimage restored once. No kernel/verifier/budget change;0newnames.',pending_whole_files=('experiments/wk-whole-kernel/STATUS.md',),patch_edits=patches,coalesce_pending=True)
 print(commit,flush=True)
if __name__=='__main__':main()
