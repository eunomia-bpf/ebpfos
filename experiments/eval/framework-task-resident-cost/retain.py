"""Keep replayable compressed inputs and compare the complete CSV extraction."""
from pathlib import Path
import argparse,csv,gzip,json,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/framework-task-resident-cost-current.json'
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table

def archive(raw,build):
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=3)as z:
  for p in sorted(build.rglob('*')):
   if p.is_file()and not p.is_symlink()and 'guests'not in p.relative_to(build).parts:
    z.write(p,'build/'+str(p.relative_to(build)))
  for p in sorted(HERE.iterdir()):
   if p.suffix in ['.py','.c','.csv','.md','.json']:z.write(p,'repository/'+str(p.relative_to(ROOT)))
  for name in ['experiments/eval/framework-task-file/report.py','runtime/measure/measurement.py','runtime/measure/measure.py','runtime/measure/measurement_build.py','runtime/link/host/function_measure.cpp','runtime/link/host/entry_observer.h','tests/test_runtime_measurement_tables.py']:
   z.write(ROOT/name,'repository/'+name)
  for p in sorted(raw.rglob('*')):
   if p.is_file()and p.name!='replay-inputs.zip':z.write(p,'raw/'+str(p.relative_to(raw)))
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
  assert z.testzip()is None
  summary=dict(members=len(z.infolist()),uncompressed_bytes=sum(p.file_size for p in z.infolist()),compressed_bytes=sum(p.compress_size for p in z.infolist()),CRC_readback='pass',scope='actual derived inputs and compressed raw; no canonical image/IR/BTF')
 table(HERE,'archive-summary',[summary])
 (raw/'per-function-verdicts.csv.gz').write_bytes(gzip.compress((HERE/'per-subprogram.csv').read_bytes(),mtime=0))
 print(json.dumps(summary),flush=True)

def replay(raw):
 with tempfile.TemporaryDirectory(prefix='.reader-replay-',dir=raw)as temporary:
  tmp=Path(temporary)
  with zipfile.ZipFile(raw/'replay-inputs.zip')as z:z.extractall(tmp)
  command=[sys.executable,str(tmp/'repository/experiments/eval/framework-task-resident-cost/report.py'),str(tmp/'raw'),str(tmp/'tables')]
  p=subprocess.run(command,capture_output=True)
  (raw/'independent-reader.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=p.returncode,stdout=p.stdout.decode(),stderr=p.stderr.decode(),new_compiler_calls=0,new_KVM_calls=0)).encode(),mtime=0));p.check_returncode()
  records=[]
  for path in sorted((tmp/'tables').glob('*.csv')):
   assert path.read_bytes()==(HERE/path.name).read_bytes(),path.name
   records.append(dict(table=path.name,bytes=path.stat().st_size,byte_identical=True,new_KVM_calls=0))
 table(HERE,'independent-readback',records);print('Replayed',len(records),'tables',flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['archive','replay']);args=p.parse_args();s=json.loads(STATE.read_text())
 archive(Path(s['raw']),Path(s['build']))if args.action=='archive'else replay(Path(s['raw']))
