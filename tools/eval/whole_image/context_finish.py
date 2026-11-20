"""Report retained context artifacts and current shared-reader observations."""
from pathlib import Path
import gzip,json,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import table
from tools.eval.cli import command as evaluation_command

def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/context-readmission-current.json').read_text())
 raw,out=Path(state['raw']),Path(state['out'])
 archive=raw/'derived-inputs.zip';members=None
 if archive.is_file():
  with zipfile.ZipFile(archive) as saved:members=len(saved.namelist())
 table(out,'archives',[dict(archive=str(archive),members=members,
  bytes=archive.stat().st_size if archive.is_file() else None,CRC='not_checked',
  actual_regular_member_readbacks=0,actual_symlink_readbacks=0,canonical_copies=0)])
 result=out/'reader-observations';result.mkdir(parents=True,exist_ok=True)
 (result/'preparation.csv').write_bytes((out/'preparation.csv').read_bytes())
 reader=Path(__file__).with_name('context_report.py')
 command=subprocess.run([*evaluation_command(reader),str(raw),str(result)],capture_output=True)
 (raw/'independent-reader.json.gz').write_bytes(gzip.compress(json.dumps(dict(
  rc=command.returncode,compiler_calls=0,KVM_calls=0,independent_proof_performed=False)).encode()+b'\n'+command.stdout+command.stderr,mtime=0))
 observations=[]
 for path in sorted(result.glob('*.csv')):
  if path.name=='preparation.csv':continue
  previous=out/path.name
  observations.append(dict(table=path.name,bytes=path.stat().st_size,
   byte_identical=path.read_bytes()==previous.read_bytes() if previous.is_file() else None,
   reader_rc=command.returncode,compiler_calls=0,KVM_calls=0,independent_proof_performed=False))
 table(out,'independent-readback',observations,['table','bytes','byte_identical','reader_rc',
  'compiler_calls','KVM_calls','independent_proof_performed'])
 print(json.dumps(dict(archive_members=members,observed_tables=len(observations),
  reader_rc=command.returncode,new_source_copies=0,new_compiler_calls=0,new_KVM_calls=0)),flush=True)

if __name__=='__main__':main()
