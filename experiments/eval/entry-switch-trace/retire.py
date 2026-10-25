"""Retire only pushed inactive switch-pricing views, then replay packed outputs."""
from pathlib import Path
import gzip,json,stat,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'experiments/eval/named-file-costs'))
from retire import remove,pushed
sys.path.insert(0,str(HERE))
from replay import check
from runtime.measure.measurement import table
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from publication import locked,submit_locked

def main():
 path=ROOT/'.build/wk-whole-kernel/entry-switch-trace-current.json';s=json.loads(path.read_text());raw,work=Path(s['raw']),Path(s['build'])
 while True:
  try:checked=pushed(HERE);break
  except RuntimeError:
   if '--watch'not in sys.argv:raise
   time.sleep(30)
 assert len(check(raw,HERE))==21
 candidates=[work,*[p for p in (raw/'kvm').iterdir() if p.is_dir()]]
 def size(p):return sum(x.lstat().st_blocks*512 for x in p.rglob('*') if stat.S_ISREG(x.lstat().st_mode))
 records=[remove(p,'complete;exact analysis/CSV pushed;original guest tar/readers retained') for p in sorted(candidates,key=size,reverse=True)]
 replayed=check(raw,HERE);assert len(replayed)==21
 total=sum(x['allocated_regular_file_path_bytes']for x in records)
 table(HERE,'retirement',records);table(HERE,'retirement-readback',[dict(pushed_analyses_and_CSVs=checked,primary_CSVs_replayed=len(replayed),byte_equal=1,allocated_path_bytes_removed=total,compiler_calls=0,KVM_calls=0)])
 (raw/'retirement.json.gz').write_bytes(gzip.compress(json.dumps(dict(records=records,checked=checked,replayed=replayed)).encode(),mtime=0))
 s['phase']='pushed;build/9 duplicate guest exports retired;21 tables replayed from packed outputs';path.write_text(json.dumps(s))
 with locked(ROOT) as phase:
  p=HERE/'analysis.md';p.write_text(p.read_text()+'\nAfter exact pushed analysis/key CSV checks, [retirement](retirement.csv) removes '+str(total)+' allocated regular-file path bytes from the completed build and nine duplicate guest exports, largest first. All original packed outputs and source/reader inputs remain compressed. Twenty-one primary tables replay byte-identically after removal with no compiler/KVM calls ([checks](retirement-readback.csv)).\n')
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';status.write_text(status.read_text().replace('two owned builds:census<1GB+switch-trace<100MB;','one owned census build<1GB;switch-trace build/9 duplicate exports retired'+str(total)+' allocated path bytes after push,21 tables replay;'))
  submit_locked(ROOT,phase,[str(x.relative_to(ROOT)) for x in [p,HERE/'retirement.csv',HERE/'retirement-readback.csv',status]],note='WK retired pushed switch-trace build and9 duplicate guest exports,largest first: '+str(total)+' allocated path bytes;21 primary CSVs replayed after removal,compiler/KVM0. Nine actual packed KVM outputs and readback inputs retained.')
 print(json.dumps(dict(removed_bytes=total,primary_tables_replayed=len(replayed))),flush=True)
if __name__=='__main__':main()
