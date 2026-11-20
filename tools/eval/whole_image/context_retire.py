"""Record retained context artifacts without deleting builds or replaying source copies."""
from pathlib import Path
import gzip,json,sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import table

def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/context-readmission-current.json').read_text())
 out,raw,work=map(Path,[state['out'],state['raw'],state['build']])
 archive=raw/'derived-inputs.zip'
 record=dict(build=str(work),build_exists=work.exists(),archive=str(archive),
  archive_exists=archive.is_file(),archive_bytes=archive.stat().st_size if archive.is_file() else None,
  outputs_deleted=0,new_source_copies=0,compiler_calls=0,KVM_calls=0,status='retained')
 table(out,'build-retirement',[record])
 (raw/'build-retirement.json.gz').write_bytes(gzip.compress(json.dumps(record).encode(),mtime=0))
 print(json.dumps(record),flush=True)

if __name__=='__main__':main()
