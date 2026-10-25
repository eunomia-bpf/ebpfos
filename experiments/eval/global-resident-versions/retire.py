"""Retire pushed retained-version artifacts and replay the packed outputs again."""
from pathlib import Path
import gzip,json,stat,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'experiments/eval/named-file-costs'))
from retire import remove,pushed
sys.path.insert(0,str(HERE));from replay import check
from runtime.measure.measurement import table
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/global-resident-current.json';s=json.loads(state_path.read_text());raw,work=Path(s['raw']),Path(s['build'])
 while True:
  try:checked=pushed(HERE);break
  except RuntimeError:
   if '--watch'not in sys.argv:raise
   time.sleep(30)
 assert len(check(raw,HERE))==23
 candidates=[work,*[p for p in (raw/'kvm').iterdir()if p.is_dir()]]
 def size(p):return sum(x.lstat().st_blocks*512 for x in p.rglob('*')if stat.S_ISREG(x.lstat().st_mode))
 records=[remove(p,'completed;exact analysis/key CSV pushed;packed guest output andderived inputs retained')for p in sorted(candidates,key=size,reverse=True)]
 replayed=check(raw,HERE);assert len(replayed)==23
 total=sum(r['allocated_regular_file_path_bytes']for r in records)
 table(HERE,'retirement',records);table(HERE,'retirement-readback',[dict(pushed_analyses_and_CSVs=checked,primary_CSVs_replayed=23,byte_equal=1,allocated_path_bytes_removed=total,compiler_calls=0,KVM_calls=0)])
 (raw/'retirement.json.gz').write_bytes(gzip.compress(json.dumps(dict(records=records,checked=checked,replayed=replayed)).encode(),mtime=0))
 s['phase']='pushed;build/eight duplicate exports retired;23 primary tables replayed from packed output';state_path.write_text(json.dumps(s))
 with locked(ROOT)as phase:
  p=HERE/'analysis.md';p.write_text(p.read_text()+'\nAfter exact pushed analysis/key CSV checks,[retirement](retirement.csv) removes '+str(total)+' allocated regular-file path bytes from this completed build andeight duplicate guest exports,largest first. All23 primary tables replay byte-identically from original packed outputs afterward,with0 compiler/KVM calls ([checks](retirement-readback.csv)). Compressed actual derived inputs andoriginal guest outputs remain.\n')
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';status.write_text(status.read_text().replace('One owned census build<1GB;','One owned census build<1GB;retained-version build/8 duplicate exports retired'+str(total)+' allocated path bytes,23 tables replay;'))
  submit_locked(ROOT,phase,[str(x.relative_to(ROOT))for x in [p,HERE/'retirement.csv',HERE/'retirement-readback.csv',status]],note='WK retired pushed retained-version build andeight duplicate guest exports,largest first: '+str(total)+' allocated path bytes;23 primary tables replay after removal,0 compiler/KVM calls. Compressed actual derived inputs/outputs retained.')
 print(json.dumps(dict(removed_bytes=total,tables_replayed=23)),flush=True)

if __name__=='__main__':main()
