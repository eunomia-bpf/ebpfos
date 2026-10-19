"""Publish the completed cleanup and exact audit through the owned-hunk phase."""
from pathlib import Path
import difflib,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from owned_rows import publish

def main():
 lesson='docs/lessons/disk-pressure.md';base=subprocess.check_output(['git','show','HEAD:'+lesson],cwd=ROOT).decode();working=(ROOT/lesson).read_text();marker='The [October19 SQLite cleanup audit]';start=working.index(marker);block=working[start:].split('\n\n',1)[0].rstrip()+'\n';patches={}
 if marker not in base:
  updated=base.rstrip()+'\n\n'+block
  oldid=subprocess.check_output(['git','hash-object','--stdin'],cwd=ROOT,input=base.encode()).decode().strip();newid=subprocess.check_output(['git','hash-object','-w','--stdin'],cwd=ROOT,input=updated.encode()).decode().strip()
  patches[lesson]=('diff --git a/'+lesson+' b/'+lesson+'\nindex '+oldid+'..'+newid+' 100644\n'+''.join(difflib.unified_diff(base.splitlines(keepends=True),updated.splitlines(keepends=True),fromfile='a/'+lesson,tofile='b/'+lesson))).encode()
 relative=['experiments/eval/sqlite-cli-agent-20261019/'+n for n in ['analysis.md','retirement.csv','retirement-readback.csv','recursive-readback.csv','recursive-retirement-controls.csv','retire.py','publish_cleanup.py']]
 relative+=['experiments/wk-whole-kernel/retire_eval_raw.py','experiments/wk-whole-kernel/test_retirement_extracts.py','experiments/wk-whole-kernel/open_image_watch.py','experiments/wk-whole-kernel/test_open_image_watch.py','experiments/wk-whole-kernel/report-only-cache-key/analysis.md','experiments/wk-whole-kernel/report-only-cache-key/controls.csv','experiments/wk-whole-kernel/report-only-cache-key/supervisor-reload.csv','docs/lessons/whole-image-course-correction.md']
 status='experiments/wk-whole-kernel/STATUS.md';line=next(l for l in(ROOT/status).read_text().splitlines()if l.startswith('Disk:'))
 commit=publish(ROOT,relative,{status:('Disk:',line)},'WK removed finished pushed CLI raw/build,largest first:261447680 allocated regular-file path bytes;earlier inactive service raw89743360.18 packed primary tables/9exports/33497members checked before deletion. Cleanup audit distinguishes20top-level predelete readbacks from48total already-pushed analyses/CSVs,all48 independently verified after deletion. Recursive shared gate now rejects unpublished nested CSVs;actual localGitcontrol passes. Raw replay nowunavailable;source/key data andhistorical replay result remain. Compiler-key projection nowexcludes three pure publication/retirement helpers;all13 supervisor controls pass,real compiler-rule sensitivity retained. No compiler/KVM rerun;canonical assets/two latest full corpora untouched.',pending_whole_files=(status,),patch_edits=patches)
 print(commit,flush=True)

if __name__=='__main__':main()
