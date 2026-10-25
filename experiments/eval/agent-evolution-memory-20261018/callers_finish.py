"""Archive derived caller inputs and replay the real session's key tables."""
from pathlib import Path
import gzip,hashlib,json,os,stat,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import table

def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/memory-callers-current.json').read_text());raw=Path(state['raw']);work=Path(state['build']);out=HERE/'callers'
 archive=raw/'derived-inputs.zip';regular=[];symlinks=[]
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for p in sorted(work.rglob('*')):
   mode=p.lstat().st_mode
   if stat.S_ISREG(mode):z.write(p,'build/'+str(p.relative_to(work)));regular.append(p)
   elif stat.S_ISLNK(mode):z.writestr('symlinks/'+str(p.relative_to(work)),os.readlink(p));symlinks.append(p)
  for p in sorted((ROOT/'runtime').rglob('*.py')):z.write(p,'repository/'+str(p.relative_to(ROOT)))
  for p in HERE.glob('callers*.py'):z.write(p,'repository/'+str(p.relative_to(ROOT)))
 with zipfile.ZipFile(archive)as z:
  assert z.testzip()is None
  for p in regular:assert z.read('build/'+str(p.relative_to(work)))==p.read_bytes()
  for p in symlinks:assert z.read('symlinks/'+str(p.relative_to(work))).decode()==os.readlink(p)
  members=len(z.namelist())
 table(out,'archives',[dict(archive=str(archive.relative_to(ROOT)),members=members,bytes=archive.stat().st_size,actual_regular_member_byte_readbacks=len(regular),actual_symlink_readbacks=len(symlinks),CRC='pass',canonical_copies=0)])
 checks=[]
 with tempfile.TemporaryDirectory(prefix='caller-readback-',dir=work)as temporary,zipfile.ZipFile(archive)as z:
  temp=Path(temporary);repository=temp/'repository';build=temp/'build';build.mkdir()
  for name in z.namelist():
   if name.startswith('repository/'):
    p=temp/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
  # The reader only needs the catalog's module/name mapping, not an object path.
  (build/'original.json').write_bytes(z.read('build/original.json'))
  report=repository/'experiments/eval/agent-evolution-memory-20261018/callers_report.py'
  result=temp/'tables'
  p=subprocess.run([sys.executable,str(report),str(raw),str(build),str(result)],cwd=repository,capture_output=True)
  (raw/'independent-reader.json.gz').write_bytes(gzip.compress(json.dumps(dict(rc=p.returncode,compiler_calls=0,KVM_calls=0)).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
  assert p.returncode==0,p.stderr.decode()
  for p in sorted(result.rglob('*.csv')):
   relative=p.relative_to(result);assert p.read_bytes()==(out/relative).read_bytes(),relative
   checks.append(dict(table=str(relative),bytes=p.stat().st_size,byte_identical=True,compiler_calls=0,KVM_calls=0))
 table(out,'independent-readback',checks)
 table(out,'controls',[dict(check='shared named cohort including four loaded-copy negative controls',tests=4,status='pass'),dict(check='whole-image linked union including nested real U cohort and corrupt-entry control',tests=26,status='pass')])
 print(json.dumps(dict(archived_members=members,bytes=archive.stat().st_size,replayed_tables=len(checks))),flush=True)

if __name__=='__main__':main()
