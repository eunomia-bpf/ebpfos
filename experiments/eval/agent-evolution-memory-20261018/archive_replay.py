"""Check packed exports, replay solely from them, and plan normalized-view retirement."""
from pathlib import Path,PurePosixPath
import gzip,hashlib,json,shutil,stat,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table,table_rows
def export_rows(archive):
 with tarfile.open(archive,'r:gz')as t:
  for member in t:
   if not member.isfile():continue
   name=member.name.removeprefix('./');parts=PurePosixPath(name)
   if parts.is_absolute()or'..'in parts.parts:raise ValueError('export escapes its receipt directory')
   yield name,t.extractfile(member).read()
def check_archive(archive):
 directory=archive.with_name(archive.name.removesuffix('-output.tar.gz'));assert directory.is_dir()and not directory.is_symlink()
 expected=set();files=[]
 for name,data in export_rows(archive):
  path=directory/(name+'.gz');assert path.is_file()and gzip.decompress(path.read_bytes())==data,path;expected.add(path);files.append(path)
 assert expected=={p for p in directory.rglob('*')if p.is_file()},directory
 return dict(path=str(directory.relative_to(ROOT)),regular_files=len(files),allocated_regular_file_path_bytes=sum(p.lstat().st_blocks*512 for p in files),archive=str(archive.relative_to(ROOT)),archive_bytes=archive.stat().st_size,actual_member_byte_readbacks=len(files),scope='normalized gzip views;original packed guest output retained;path allocation,not unique/net bytes')
def expand_run(source,target):
 target.mkdir(parents=True);exports=target/'kvm';exports.mkdir()
 for p in source.iterdir():
  if p.is_file():(target/p.name).symlink_to(p)
 for p in(source/'kvm').iterdir():
  if p.is_file():(exports/p.name).symlink_to(p)
 for archive in sorted((source/'kvm').glob('*-output.tar.gz')):
  arm=archive.name.removesuffix('-output.tar.gz');directory=exports/arm;directory.mkdir()
  for name,data in export_rows(archive):
   p=directory/(name+'.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data,mtime=0))
 return target
def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/agent-evolution-memory-current.json').read_text());raw=Path(state['raw']);build=Path(state['build']);packed_only='--packed-only'in sys.argv;created=not build.exists();build.mkdir(exist_ok=True)
 plan=table_rows(HERE,'normalized-retirement-plan')if packed_only else[check_archive(p)for p in sorted(raw.rglob('*-output.tar.gz'))]
 assert len(plan)==10
 if not packed_only:table(HERE,'normalized-retirement-plan',plan)
 work=build/'packed-replay';assert not work.exists();work.mkdir();checks=[]
 try:
  for name in ['', 'round2']:
   source=raw/name;out=HERE/name;mirror=expand_run(source,work/('receipts-'+(name or'round1')));result=work/('tables-'+(name or'round1'));result.mkdir()
   workspace=work/'source';(workspace/'runtime').mkdir(parents=True,exist_ok=True);(workspace/'runtime/__init__.py').write_text('');(workspace/'runtime/measure/measurement.py').write_bytes(gzip.decompress((source/'common-reader-source.py.gz').read_bytes()))
   functional=workspace/'experiments/eval/framework-evolution/report.py';functional.parent.mkdir(parents=True,exist_ok=True);functional.write_bytes(gzip.decompress((source/'functional-reader-source.py.gz').read_bytes()))
   code='import sys,importlib.util;from pathlib import Path;sys.path.insert(0,sys.argv[1]);s=importlib.util.spec_from_file_location("packed_reader",sys.argv[2]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.report(Path(sys.argv[3]),Path(sys.argv[4]))'
   p=subprocess.run([sys.executable,'-c',code,str(workspace),str(functional),str(mirror),str(result)],capture_output=True);assert p.returncode==0,p.stderr.decode()
   for path in sorted(result.glob('*.csv')):
    assert path.read_bytes()==(out/path.name).read_bytes(),path
    checks.append(dict(round=name or'round1',table=path.name,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),match='byte identical from original output.tar.gz only',normalized_original_reads=0,compiler_calls=0,KVM_calls=0))
   shutil.rmtree(mirror);shutil.rmtree(result)
  table(HERE,'packed-replay',checks);(raw/('packed-replay-after-retirement.json.gz'if packed_only else'packed-replay.json.gz')).write_bytes(gzip.compress(json.dumps(dict(archives=len(plan),normalized_original_byte_readbacks=0 if packed_only else sum(int(r['regular_files'])for r in plan),tables=len(checks),compiler_calls=0,KVM_calls=0)).encode(),mtime=0))
 finally:
  shutil.rmtree(work)
  if created:build.rmdir()
 print(json.dumps(dict(archives=len(plan),normalized_files=sum(int(r['regular_files'])for r in plan),path_bytes=sum(int(r['allocated_regular_file_path_bytes'])for r in plan),tables=len(checks),packed_only=packed_only)),flush=True)
if __name__=='__main__':main()
