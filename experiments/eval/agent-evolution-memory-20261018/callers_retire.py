"""Retire the owned caller build only after its analysis and CSVs are pushed."""
from pathlib import Path
import gzip,json,os,stat,subprocess,sys,tempfile,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'experiments/eval/named-file-costs'))
from retire import remove,pushed
from runtime.measure.measurement import table,table_rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from publication import git,locked,submit_locked

def main():
 out=HERE/'callers'
 while True:
  try:
   checked=pushed(out)
   for p in (out/'live').glob('*.csv'):
    if git(ROOT,'show','origin/main:'+str(p.relative_to(ROOT)))!=p.read_bytes():
     raise RuntimeError('caller entry evidence not yet pushed: '+str(p))
    checked+=1
   break
  except RuntimeError:
   if '--watch'not in sys.argv:raise
   time.sleep(30)
 state_path=ROOT/'.build/wk-whole-kernel/memory-callers-current.json'
 state=json.loads(state_path.read_text());work=Path(state['build']);raw=Path(state['raw']);archive=raw/'derived-inputs.zip'
 with zipfile.ZipFile(archive)as z:
  assert z.testzip()is None
  for p in work.rglob('*'):
   mode=p.lstat().st_mode
   if stat.S_ISREG(mode):assert z.read('build/'+str(p.relative_to(work)))==p.read_bytes()
   elif stat.S_ISLNK(mode):assert z.read('symlinks/'+str(p.relative_to(work))).decode()==os.readlink(p)
  record=remove(work,'pushed compressed caller-composition build; original guest outputs retained')
  with tempfile.TemporaryDirectory(prefix='wk-caller-retirement-',dir=ROOT/'.build/wk-whole-kernel')as temporary:
   temp=Path(temporary);repository=temp/'repository';build=temp/'build';build.mkdir()
   for name in z.namelist():
    if name.startswith('repository/'):
     p=temp/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
   (build/'original.json').write_bytes(z.read('build/original.json'))
   report=repository/'experiments/eval/agent-evolution-memory-20261018/callers_report.py';result=temp/'tables'
   p=subprocess.run([sys.executable,str(report),str(raw),str(build),str(result)],cwd=repository,capture_output=True)
   assert p.returncode==0,p.stderr.decode()
   replay=0
   for p in result.rglob('*.csv'):
    assert p.read_bytes()==(out/p.relative_to(result)).read_bytes();replay+=1
 table(out,'build-retirement',[record])
 table(out,'retirement-readback',[dict(pushed_analyses_and_tables=checked,primary_tables_replayed=replay,owned_build_absent=not work.exists(),compiler_calls=0,KVM_calls=0)])
 (raw/'build-retirement.json.gz').write_bytes(gzip.compress(json.dumps(dict(record=record,checked=checked,replayed_tables=replay)).encode(),mtime=0))
 state['phase']='pushed; owned build retired; derived inputs and original guest outputs compressed';state_path.write_text(json.dumps(state))
 p=out/'analysis.md';p.write_text(p.read_text()+'\nAfter pushed analysis/key CSV andexact archive readback,[build retirement](build-retirement.csv) removes'+str(record['allocated_regular_file_path_bytes'])+' allocated regular-file path bytes. The archived reader then reproduces'+str(replay)+' primary tables after removal,with0 compiler/KVM calls. Actual guest outputs andderived inputs stay compressed.\n')
 paths=[str(p.relative_to(ROOT)),str((out/'build-retirement.csv').relative_to(ROOT)),str((out/'retirement-readback.csv').relative_to(ROOT))]
 with locked(ROOT)as phase:
  p=ROOT/'experiments/wk-whole-kernel/STATUS.md';p.write_text(p.read_text().replace('Two owned builds:active census<1GB+caller composition<100MB.','One owned build:active census<1GB;caller composition retired'+str(record['allocated_regular_file_path_bytes'])+' allocated path bytes after push,'+str(replay)+' tables replay after removal.'));paths.append(str(p.relative_to(ROOT)))
  submit_locked(ROOT,phase,paths,note='WK retired pushed caller-composition build: '+str(record['allocated_regular_file_path_bytes'])+' allocated regular-file path bytes after'+str(checked)+' pushed analysis/CSV checks;'+str(replay)+' primary tables replay after removal,compiler/KVM0. Compressed derived inputs/guest outputs retained.')
 print(json.dumps(dict(record=record,replayed_tables=replay)),flush=True)

if __name__=='__main__':main()
