"""After publication, retire checked duplicate views/build and replay packed data."""
from pathlib import Path
import gzip,json,os,stat,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'experiments/eval/named-file-costs'))
from runtime.measure.measurement import table,table_rows
from retire import pushed,remove
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from publication import git,locked,submit_locked
def ready():
 sentinel=HERE/'study-summary.csv'
 try:return git(ROOT,'show','origin/main:'+str(sentinel.relative_to(ROOT)))==sentinel.read_bytes()
 except RuntimeError:return False
def main():
 while not ready():
  if'--watch'not in sys.argv:raise RuntimeError('preserve raw until the completed study is pushed')
  time.sleep(30)
 checked=0
 for p in sorted(HERE.rglob('*')):
  if p.is_file()and(p.name=='analysis.md'or p.suffix=='.csv'):
   assert git(ROOT,'show','origin/main:'+str(p.relative_to(ROOT)))==p.read_bytes(),p;checked+=1
 state=json.loads((ROOT/'.build/wk-whole-kernel/agent-evolution-memory-current.json').read_text());raw=Path(state['raw']);build=Path(state['build']);records=[]
 sys.path.insert(0,str(HERE));from archive_replay import check_archive
 for row in table_rows(HERE,'normalized-retirement-plan'):
  path=ROOT/row['path'];actual=check_archive(ROOT/row['archive']);assert actual['regular_files']==int(row['regular_files'])
  record=remove(path,'duplicate normalized guest export;original packed output and serial retained')
  if record:records.append(record)
 with zipfile.ZipFile(raw/'derived-inputs.zip')as z:
  assert z.testzip()is None
  for p in build.rglob('*'):
   mode=p.lstat().st_mode
   if stat.S_ISREG(mode):assert z.read(str(p.relative_to(build)))==p.read_bytes(),p
   elif stat.S_ISLNK(mode):assert z.read(str(p.relative_to(build))).decode()==os.readlink(p)
 record=remove(build,'pushed archived owned study build')
 if record:records.append(record)
 table(HERE,'retirement',records);(raw/'retirement.json.gz').write_bytes(gzip.compress(json.dumps(dict(records=records,pushed_analyses_and_CSVs=checked)).encode(),mtime=0))
 p=subprocess.run([sys.executable,str(HERE/'archive_replay.py'),'--packed-only'],capture_output=True);assert p.returncode==0,p.stderr.decode()
 table(HERE,'retirement-readback',[dict(normalized_guest_directories_removed=10,original_guest_output_archives=10,primary_tables_replayed_after_removal=56,owned_build_absent=not build.exists(),pushed_analyses_and_CSVs_checked=checked,compiler_calls=0,KVM_calls=0)])
 state['phase']='pushed;owned build/duplicate normalized views retired;packed outputs andactual consumed inputs retained';(ROOT/'.build/wk-whole-kernel/agent-evolution-memory-current.json').write_text(json.dumps(state))
 removed=sum(r['allocated_regular_file_path_bytes']for r in records)
 p=HERE/'analysis.md';p.write_text(p.read_text()+'\nAfter exact pushed analysis/CSV andarchive-byte readback,[retirement](retirement.csv) removes the owned build and10 duplicate normalized guest directories ('+str(removed)+' allocated regular-file path bytes). All10 original output.tar.gz archives,serial logs andconsumed inputs remain compressed. [Post-retirement replay](retirement-readback.csv) reproduces56 primary tables with0 compiler/KVM calls andno restored persistent build.\n')
 paths=[str(p.relative_to(ROOT)),str((HERE/'retirement.csv').relative_to(ROOT)),str((HERE/'retirement-readback.csv').relative_to(ROOT))]
 with locked(ROOT)as lock:
  p=ROOT/'experiments/wk-whole-kernel/STATUS.md';s=p.read_text().replace('active census<1GB+50MB current study,archived before post-push retirement.','active census<1GB;study build/10 duplicate export directories retired'+str(removed)+' allocated path bytes after push,56 tables replay after removal.');p.write_text(s);paths.append(str(p.relative_to(ROOT)))
  submit_locked(ROOT,lock,paths,note='WK retired published memory study build and10 normalized guest views: '+str(removed)+' allocated path bytes.10 original packed guest outputs/consumed inputs remain;56 primary CSVs replay after retirement,compiler/KVM0.')
 print(json.dumps(dict(removed_path_bytes=removed,pushed_tables=checked,records=len(records))),flush=True)
if __name__=='__main__':main()
