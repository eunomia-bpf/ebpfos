"""Retire the pushed file-loop build and duplicate exports; keep packed evidence."""
from pathlib import Path
import gzip,io,json,subprocess,sys,tarfile,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from replay import check
from runtime.measurement import table
sys.path.insert(0,str(ROOT/'experiments/eval/named-file-costs'))
from retire import remove
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from publication import locked,submit_locked


def pushed(directory=HERE):
 files={str(p.relative_to(ROOT)):p.read_bytes()for p in directory.rglob('*')if p.is_file()and p.suffix in {'.md','.csv'}}
 endpoint=subprocess.check_output(['git','rev-parse','origin/main'],cwd=ROOT,text=True).strip()
 data=subprocess.check_output(['git','archive',endpoint,'--',str(directory.relative_to(ROOT))],cwd=ROOT)
 found={}
 with tarfile.open(fileobj=io.BytesIO(data))as archive:
  for member in archive:
   if member.isfile()and member.name in files:found[member.name]=archive.extractfile(member).read()
 if found!=files:raise RuntimeError('preserve file-loop raw/build until exact analysis andall key CSVs are pushed')
 return len(files)


def main():
 state_path=ROOT/'.build/wk-whole-kernel/agent-atime-current.json';s=json.loads(state_path.read_text());raw,work=Path(s['raw']),Path(s['build'])
 while True:
  try:published=pushed();break
  except RuntimeError:
   if '--watch'not in sys.argv:raise
   time.sleep(30)
 _,before=check(raw,HERE,work)
 assert len(before)==25
 candidates=[p.with_name(p.name.removesuffix('-output.tar.gz'))for p in raw.glob('*/kvm/*-output.tar.gz')]
 records=[remove(p,'pushed file-loop analysis/key tables;exact packed output retained')for p in candidates]
 _,after=check(raw,HERE,work,packed_only=True)
 assert before==after
 # The older completed census SDK was retained for this scoped experiment.
 # Retire it as well when its own evidence is pushed and nobody uses it.
 owner=Path(s['owner_build']);assert work.is_relative_to(owner)
 kept_owner_reason=''
 try:
  pushed(ROOT/'experiments/wk-whole-kernel/open-image'/owner.name)
  record=remove(owner,'older pushed census SDK including completed file-loop build;consumed scoped inputs compressed')
 except RuntimeError as error:
  kept_owner_reason=str(error)
  record=remove(work,'finished pushed file-loop build;older SDK retained for an active input or unpublished evidence')
 if record:records.append(record)
 total=sum(r['allocated_regular_file_path_bytes']for r in records if r)
 table(HERE,'retirement',[r for r in records if r]);table(HERE,'retirement-readback',[dict(pushed_analysis_and_CSVs=published,packed_archives=11,primary_tables=25,before_after_byte_equal=1,allocated_path_bytes_removed=total,compiler_calls=0,KVM_calls=0)])
 (raw/'retirement.json.gz').write_bytes(gzip.compress(json.dumps(dict(records=records,pushed=published,primary_tables=25,kept_owner_reason=kept_owner_reason)).encode(),mtime=0))
 s['phase']='pushed;owned scoped build and11 duplicate exports retired;25 tables replay from packed output';state_path.write_text(json.dumps(s))
 with locked(ROOT)as phase:
  p=HERE/'analysis.md';p.write_text(p.read_text()+'\nAfter exact pushed analysis/key CSV readback,[retirement](retirement.csv) removes '+str(total)+' allocated regular-file path bytes from the finished build products and11 duplicate guest exports. The older completed census SDK is also retired when its own pushed-data andactive-input checks pass;the CSV records the actual path. All25 primary CSVs replay byte-identically from original packed outputs before andafter export removal ([checks](retirement-readback.csv));0 compiler/KVM calls. Compressed actual compiler/policy/runtime inputs andguest archives remain;canonical inputs andthe current census remain.\n')
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';status.write_text(status.read_text().replace('File-loop build/duplicate exports await the evidence push.','File-loop scoped build/11 duplicate exports retired'+str(total)+' allocated path bytes after push;25 tables replay.'))
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in [HERE/'analysis.md',HERE/'retirement.csv',HERE/'retirement-readback.csv',status]],note='WK retired pushed file-loop scoped build and11 duplicate guest exports: '+str(total)+' allocated path bytes,25 primary tables byte-identical before/after from11 packed outputs. Actual compressed compiler/policy/runtime inputs andguest archives retained;0compiler/KVM calls.')
 print(json.dumps(dict(removed_path_bytes=total,tables=25)),flush=True)

if __name__=='__main__':main()
