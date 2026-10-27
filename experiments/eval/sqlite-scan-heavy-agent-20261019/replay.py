"""Rebuild exported-pair tables solely from packed guest outputs and frozen readers."""
from pathlib import Path
import gzip,hashlib,json,shutil,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'tools/eval/whole_image'),str(ROOT/'experiments/eval/agent-evolution-memory-20261018')]
from runtime.measure.measurement import table
from archive_replay import check_archive,export_rows
from publication import submit
STATE=ROOT/'.build/wk-whole-kernel/sqlite-scan-heavy-agent-current.json'

def main():
 s=json.loads(STATE.read_text());raw=Path(s['raw']);runs=[name for name in ['counted','priced-1','priced-2','priced-3']if(raw/(name+'-exit.json.gz')).exists()and json.loads(gzip.decompress((raw/(name+'-exit.json.gz')).read_bytes()))['rc']==0]
 archives=[p for name in runs for p in sorted((raw/name).glob('*-output.tar.gz'))];normalized=[check_archive(p)for p in archives]
 files=['runtime/link/transactions.py','runtime/measure/measurement.py','runtime/link/pipeline.py','tools/kvm_guest/__init__.py','tools/kvm_guest/__main__.py','tools/kvm_guest/memory.py','tools/kvm_guest/export.c','tools/eval/whole_image/publication.py','experiments/eval/sqlite-process-agent-20261019/report.py','experiments/eval/sqlite-scan-heavy-agent-20261019/price_context.py']
 with zipfile.ZipFile(raw/'frozen-readers.zip','w',zipfile.ZIP_DEFLATED)as z:
  z.writestr('runtime/__init__.py','')
  for name in files:z.write(ROOT/name,name)
 checks=[]
 with tempfile.TemporaryDirectory(prefix='wk-sqlite-heavy-replay-')as folder:
  temp=Path(folder);frozen=temp/'repository'
  with zipfile.ZipFile(raw/'frozen-readers.zip')as z:z.extractall(frozen)
  mirror=temp/'raw';mirror.mkdir()
  for p in raw.glob('*-exit.json.gz'):(mirror/p.name).symlink_to(p)
  for name in s.get('interrupted_primary',[]):
   dest=mirror/name;dest.mkdir()
   for p in(raw/name).glob('*-command.json.gz'):(dest/p.name).symlink_to(p)
  for name in runs:
   dest=mirror/name;dest.mkdir()
   for p in(raw/name).iterdir():
    if p.is_file():(dest/p.name).symlink_to(p)
   for archive in sorted((raw/name).glob('*-output.tar.gz')):
    arm=archive.name.removesuffix('-output.tar.gz');target=dest/arm;target.mkdir()
    for member,data in export_rows(archive):
     p=target/(member+'.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data,mtime=0))
  state=dict(s,raw=str(mirror));statepath=temp/'state.json';statepath.write_text(json.dumps(state));out=frozen/'tables';out.mkdir();shutil.copyfile(HERE/'analysis.md',out/'analysis.md')
  p=subprocess.run([sys.executable,str(frozen/'experiments/eval/sqlite-process-agent-20261019/report.py'),'--directory',str(out),'--state',str(statepath),'--no-publish'],cwd=frozen,capture_output=True)
  (raw/'packed-table-replay.log.gz').write_bytes(gzip.compress(p.stdout+p.stderr,mtime=0));assert p.returncode==0,p.stderr.decode()
  # Derive native-only comparisons andcost scopes from regenerated decisions,
  # not the current published main-intake or the first-copy snapshot.
  code='import sys;from pathlib import Path;sys.path[:0]=[sys.argv[1],sys.argv[2]];from runtime.measure.measurement import table_rows;from price_context import summarize_prices;out=Path(sys.argv[3]);summarize_prices(out,[dict(run=r["run"])for r in table_rows(out,"decisions")if r["arm"]=="compiled"and r["run"].startswith("priced")])'
  p=subprocess.run([sys.executable,'-c',code,str(frozen),str(frozen/'experiments/eval/sqlite-scan-heavy-agent-20261019'),str(out)],cwd=frozen,capture_output=True)
  (raw/'packed-cost-context-replay.log.gz').write_bytes(gzip.compress(p.stdout+p.stderr,mtime=0));assert p.returncode==0,p.stderr.decode()
  for p in sorted(out.rglob('*.csv')):
   name=str(p.relative_to(out));assert p.read_bytes()==(HERE/name).read_bytes(),name
   checks.append(dict(table=name,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),match='byte-identical from original packed guest exports',new_compiler_calls=0,new_KVM_calls=0))
 table(HERE,'packed-replay',checks);table(HERE,'replay-summary',[dict(runtime_pairs=len(runs),packed_KVM_outputs=len(archives),table_parts=len(checks),normalized_member_readbacks=sum(r['actual_member_byte_readbacks']for r in normalized),new_compiler_calls=0,new_KVM_calls=0)])
 (raw/'packed-table-replay.json.gz').write_bytes(gzip.compress(json.dumps(dict(tables=checks,normalized=normalized)).encode(),mtime=0));submit(ROOT,[HERE/'packed-replay.csv',HERE/'replay-summary.csv',Path(__file__)],note=f'WK32/100 SQLite replay:{len(checks)} table parts match {len(archives)} packed runtime guest exports with frozen readers;no compiler/KVM reruns. Auxiliary controls remain separate.')
 print(json.dumps(dict(runtime_pairs=len(runs),tables=len(checks))),flush=True)

if __name__=='__main__':main()
