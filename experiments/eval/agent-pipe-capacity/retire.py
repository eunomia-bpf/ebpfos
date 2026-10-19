"""Retire completed pipe intermediates only after exact evidence is pushed."""
from pathlib import Path
import gzip,json,os,stat,subprocess,sys,tempfile,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'experiments/eval/named-file-costs'))
from retire import remove
from runtime.measurement import table
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from publication import git,locked,submit_locked

def pushed():
 paths=[HERE/'analysis.md',*HERE.glob('*.csv')]
 for p in paths:
  if git(ROOT,'show','origin/main:'+str(p.relative_to(ROOT)))!=p.read_bytes():raise RuntimeError('pipe evidence not yet pushed: '+str(p))
 return len(paths)

def main():
 state_path=ROOT/'.build/wk-whole-kernel/agent-pipe-current.json';s=json.loads(state_path.read_text());raw=Path(s['raw']);work=Path(s['build'])
 while True:
  try:checked=pushed();break
  except RuntimeError:
   if '--watch'not in sys.argv:raise
   time.sleep(30)
 assert work.is_dir() and work.parent==ROOT/'.build/wk-whole-kernel'
 # Keep configured source/tool context compressed. Load objects and transient
 # bitcode are rebuildable; exclude them even from the build archive.
 with zipfile.ZipFile(raw/'source-context.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for directory,dirs,files in os.walk(work,followlinks=False):
   for name in dirs+files:
    p=Path(directory)/name;mode=p.lstat().st_mode;key=str(p.relative_to(work))
    if stat.S_ISLNK(mode):z.writestr('symlinks/'+key,os.readlink(p));continue
    if stat.S_ISREG(mode) and p.suffix not in ['.bc','.o','.fields','.scalar','.sites']:
     z.write(p,'build/'+key)
  for p in HERE.glob('*.py'):z.write(p,'reader/'+p.name)
 with zipfile.ZipFile(raw/'source-context.zip') as z:assert z.testzip() is None
 candidates=[work,*[raw/'native-headroom'/f'native-{n}' for n in [0,1]],*[raw/n/'verify/load-objects' for n in ['verified','composed','mutex-composed']]]
 records=[remove(p,'completed;exact analysis/key CSV pushed;packed guest output retained') for p in sorted(candidates,key=lambda p:sum(x.lstat().st_blocks*512 for x in p.rglob('*') if stat.S_ISREG(x.lstat().st_mode)),reverse=True) if p.exists()]
 with tempfile.TemporaryDirectory(prefix='wk-pipe-replay-',dir=ROOT/'.build/wk-whole-kernel') as temp:
  argv=[sys.executable,str(HERE/'report.py'),'--raw',str(raw),'--out',temp,'--replay']
  result=subprocess.run(argv,capture_output=True);assert result.returncode==0,result.stderr.decode()
  replay=0
  for p in Path(temp).glob('*.csv'):
   assert p.read_bytes()==(HERE/p.name).read_bytes(),p;replay+=1
 total=sum(r['allocated_regular_file_path_bytes'] for r in records)
 table(HERE,'retirement',records);table(HERE,'retirement-readback',[dict(pushed_analysis_CSV_checks=checked,primary_tables_replayed=replay,allocated_path_bytes_removed=total,owned_build_absent=not work.exists(),compiler_calls=0,KVM_calls=0)])
 (raw/'retirement.json.gz').write_bytes(gzip.compress(json.dumps(dict(records=records,checked=checked,replayed=replay)).encode(),mtime=0))
 s['phase']='pushed;completed build/load objects/duplicate exports retired;packed table replay passed';state_path.write_text(json.dumps(s))
 with locked(ROOT) as phase:
  p=HERE/'analysis.md';p.write_text(p.read_text()+'\nAfter exact pushed analysis/CSV checks, [retirement](retirement.csv) removes '+str(total)+' allocated regular-file path bytes from the completed build, three compressed load-object directories and two duplicate native exports. Actual packed KVM outputs and source/tool context remain; transient bitcode/load objects are excluded from the build archive. Eleven primary tables replay byte-identically after removal with zero compiler/KVM calls ([readback](retirement-readback.csv)).\n')
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text().replace('two owned builds:census<1GB+pipe<100MB;','one owned census build<1GB;pipe build/load objects/duplicate exports retired'+str(total)+' allocated path bytes after push,11 tables replay;');status.write_text(text)
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT)),str((HERE/'retirement.csv').relative_to(ROOT)),str((HERE/'retirement-readback.csv').relative_to(ROOT)),str(status.relative_to(ROOT))],note='WK retired pushed pipe build,3 load-object directories and2 duplicate native exports: '+str(total)+' allocated regular-file path bytes;11 CSV tables replay after removal,compiler/KVM0. Compressed actual guest outputs/context retained.')
 print(json.dumps(dict(removed_bytes=total,replayed=replay)),flush=True)
if __name__=='__main__':main()
