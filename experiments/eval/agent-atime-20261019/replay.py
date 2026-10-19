"""Replay all file-loop extracts from original packed KVM outputs only."""
from pathlib import Path
import gzip,hashlib,json,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/eval/agent-evolution-memory-20261018'))
from archive_replay import expand_run,check_archive
sys.path.insert(0,str(ROOT));from runtime.measurement import table


def check(raw,out,work,packed_only=False):
 archives=sorted(raw.glob('*/kvm/*-output.tar.gz'))
 assert len(archives)==11
 plan=[]if packed_only else[check_archive(p)for p in archives]
 # The completed SDK/scoped tree is intentionally retired after publication.
 # Replay only needs temporary data under a surviving owned build directory.
 temporary_root=work
 while not temporary_root.is_dir():temporary_root=temporary_root.parent
 with tempfile.TemporaryDirectory(prefix='packed-file-replay-',dir=temporary_root)as directory:
  temp=Path(directory);repository=temp/'repository';repository.mkdir()
  with zipfile.ZipFile(raw/'analysis-readers.zip')as z:
   assert z.testzip()is None;z.extractall(repository)
  (repository/'runtime/__init__.py').write_text('')
  mirror=repository/'results'/raw.name;mirror.mkdir(parents=True)
  for p in raw.iterdir():
   if p.is_file():(mirror/p.name).symlink_to(p)
   elif(p/'kvm').is_dir():expand_run(p,mirror/p.name)
  target=repository/'extracts'
  run=subprocess.run([sys.executable,str(repository/'experiments/eval/agent-atime-20261019/finish.py'),'--raw',str(mirror),'--out',str(target),'--replay'],capture_output=True)
  assert run.returncode==0,run.stderr.decode()
  checks=[]
  for p in sorted(target.rglob('*.csv')):
   relative=p.relative_to(target);original=out/relative
   assert p.read_bytes()==original.read_bytes(),str(relative)
   checks.append(dict(table=str(relative),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),result='byte identical from original packed output only',normalized_original_reads=0,compiler_calls=0,KVM_calls=0))
  assert checks
 return plan,checks


def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/agent-atime-current.json').read_text());raw,work=Path(state['raw']),Path(state['build'])
 plan,checks=check(raw,HERE,work,'--packed-only'in sys.argv)
 if plan:table(HERE,'normalized-retirement-plan',plan)
 table(HERE,'packed-replay',checks)
 (raw/'packed-replay.json.gz').write_bytes(gzip.compress(json.dumps(dict(archives=11,tables=len(checks),packed_only='--packed-only'in sys.argv,compiler_calls=0,KVM_calls=0)).encode(),mtime=0))
 print(json.dumps(dict(archives=11,tables=len(checks),normalized_files=sum(r['regular_files']for r in plan),path_bytes=sum(r['allocated_regular_file_path_bytes']for r in plan))),flush=True)

if __name__=='__main__':main()
