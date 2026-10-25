"""Retire completed transfer inputs only after exact analysis/CSV push."""
from pathlib import Path
import gzip,json,stat,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'experiments/eval/named-file-costs'))
from retire import remove,pushed
sys.path.insert(0,str(ROOT/'experiments/eval/agent-evolution-memory-20261018'))
from archive_replay import check_archive
sys.path.insert(0,str(HERE));from replay import check
from runtime.measure.measurement import table
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/agent-applications-current.json';state=json.loads(state_path.read_text())
 raw,work=Path(state['raw']),Path(state['build'])
 while True:
  try:checked=pushed(HERE);break
  except RuntimeError:
   if '--watch'not in sys.argv:raise
   time.sleep(30)
 assert len(check(raw,HERE))==14
 archives=sorted((raw/'kvm').glob('*-output.tar.gz'));assert len(archives)==6
 normalized=[check_archive(p)for p in archives]
 with zipfile.ZipFile(raw/'derived-build.zip')as z:
  assert z.testzip()is None
  for p in work.rglob('*'):
   if p.is_file()and not p.is_symlink()and 'guests'not in p.relative_to(work).parts:
    assert z.read(str(p.relative_to(work)))==p.read_bytes(),p
 def size(p):return sum(x.lstat().st_blocks*512 for x in p.rglob('*')if stat.S_ISREG(x.lstat().st_mode))
 candidates=[work,*[raw/'kvm'/p.name.removesuffix('-output.tar.gz')for p in archives]]
 records=[remove(p,'completed;exact analysis/key CSV pushed;actual derived inputs andoriginal packed outputs retained')for p in sorted(candidates,key=size,reverse=True)]
 assert all(records);assert len(check(raw,HERE))==14
 total=sum(r['allocated_regular_file_path_bytes']for r in records)
 table(HERE,'retirement',records)
 table(HERE,'retirement-readback',[dict(pushed_analyses_and_CSVs=checked,primary_tables_replayed=14,packed_outputs=6,normalized_member_readbacks=sum(r['actual_member_byte_readbacks']for r in normalized),allocated_path_bytes_removed=total,compiler_calls=0,KVM_calls=0)])
 (raw/'retirement.json.gz').write_bytes(gzip.compress(json.dumps(dict(records=records,normalized=normalized,pushed=checked)).encode(),mtime=0))
 state['phase']='pushed;finished build andsix duplicate exports retired;14 tables replay';state_path.write_text(json.dumps(state))
 with locked(ROOT)as phase:
  p=HERE/'analysis.md';p.write_text(p.read_text()+'\nAfter exact origin/main analysis/key CSV andall consumed derived-file readbacks,[retirement](retirement.csv) removes '+str(total)+' allocated regular-file path bytes from the completed build andsix duplicate exports,largest first. Fourteen tables replay byte-identically afterward;actual compressed derived inputs/original packed outputs remain. [Checks](retirement-readback.csv).\n')
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text();text+='\nLatest application-transfer build/six duplicate exports retired'+str(total)+' allocated path bytes after push;14 packed tables replay. One active census build remains.\n';status.write_text(text)
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in [HERE/'analysis.md',HERE/'retirement.csv',HERE/'retirement-readback.csv',status]],note='WK retired the pushed application-transfer build andsix duplicate guest exports,largest first: '+str(total)+' allocated path bytes.14 primary tables replay after removal;compressed actual inputs/outputs retained,canonical assets untouched;one active census build remains.')
 print(json.dumps(dict(removed_path_bytes=total,primary_tables_replayed=14)),flush=True)

if __name__=='__main__':main()
