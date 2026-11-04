"""Retire only this study's pushed build and the third-oldest WK raw payload."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,shutil,subprocess,sys,time,zipfile
from retain import ROOT,HERE,STATE,digest,packed,table

OLD=ROOT/'results/wk-local-atomic-authority-20261018T080331Z'
OLD_REPORT=ROOT/'archive/experiments/wk-whole-kernel/local-atomic-followup'

def published(directory):
 for p in [directory/'analysis.md',*sorted(directory.rglob('*.csv'))]:
  q=subprocess.run(['git','show','origin/main:'+str(p.relative_to(ROOT))],cwd=ROOT,capture_output=True)
  if q.returncode or q.stdout!=p.read_bytes():return False
 return True

def allocated(path):
 files=[p for p in path.rglob('*')if p.is_file()and not p.is_symlink()]if path.is_dir()else[path]
 return dict(path=str(path.relative_to(ROOT)),regular_files=len(files),allocated_regular_file_bytes=sum(p.stat().st_blocks*512 for p in files))

def prepare(raw,build):
 assert published(OLD_REPORT),'retain previous evidence until its analysis/CSVs are pushed'
 rows=[];archive=OLD/'replay-inputs.zip'
 with zipfile.ZipFile(archive,'a',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  existing=set(z.namelist())
  for p in sorted(OLD.rglob('*')):
   if not p.is_file()or p==archive:continue
   member='retired-raw/'+str(p.relative_to(OLD));data=p.read_bytes()
   if member in existing:assert z.read(member)==data
   else:z.writestr(member,data)
   rows.append(dict(path=str(p.relative_to(OLD)),member=member,bytes=len(data),sha256=digest(data)))
 with zipfile.ZipFile(archive)as z:
  for row in rows:assert digest(z.read(row['member']))==row['sha256']
 table(HERE/'older-raw-readback.csv',rows)
 paths=[build]+[p for p in sorted(OLD.iterdir())if p!=archive]
 plan=[dict(**allocated(p),removed=False)for p in paths if p.exists()]
 table(HERE/'retirement-plan.csv',plan)
 print(json.dumps(dict(planned_paths=len(plan),planned_allocated_bytes=sum(p['allocated_regular_file_bytes']for p in plan),older_raw_files_archived=len(rows))))

def retire(raw,build,watch):
 if (HERE/'retirement.csv').exists():return
 while not(published(HERE)and published(OLD_REPORT)):
  if not watch:
   print('Evidence queued; raw and build retained',flush=True);return
  time.sleep(30)
 assert len(list(csv.DictReader((HERE/'independent-readback.csv').open())))==35
 plan=list(csv.DictReader((HERE/'retirement-plan.csv').open()))
 with zipfile.ZipFile(OLD/'replay-inputs.zip')as z:
  for row in csv.DictReader((HERE/'older-raw-readback.csv').open()):assert digest(z.read(row['member']))==row['sha256']
 # Validate the complete plan before deleting any selected path.
 for row in plan:
  p=ROOT/row['path'];assert p==build or p.parent==OLD,p
  assert allocated(p)['allocated_regular_file_bytes']==int(row['allocated_regular_file_bytes']),p
 for row in plan:
  p=ROOT/row['path']
  if p.is_file()or p.is_symlink():p.unlink()
  else:shutil.rmtree(p)
  row['removed']=True
 table(HERE/'retirement.csv',plan)
 q=subprocess.run([sys.executable,str(HERE/'retain.py'),'replay'],cwd=ROOT,capture_output=True)
 packed(raw/'post-retirement-replay.json.gz',dict(rc=q.returncode,stdout=q.stdout.decode(),stderr=q.stderr.decode(),new_KVM_calls=0));q.check_returncode()
 amount=sum(int(r['allocated_regular_file_bytes'])for r in plan)
 p=HERE/'analysis.md';p.write_text(p.read_text()+f'\nAfter analysis and all CSVs were pushed,the [retirement](retirement.csv) removes{amount:,} allocated regular-file bytes of this owned build and the older atomic raw payload (not net filesystem space freed). The atomic raw is now ZIP-only;the latest reserved-entry and cost-aware scoped raw payloads remain. All35 tables replay byte-identically after removal. Canonical inputs and the active census are untouched.\n')
 s=json.loads(STATE.read_text());s.update(phase='result pushed; own build/older raw retired; cleanup receipt queued');STATE.write_text(json.dumps(s))
 sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
 from publication import submit
 submit(ROOT,[str(p.relative_to(ROOT))for p in [HERE/'analysis.md',HERE/'retirement.csv',HERE/'independent-readback.csv']])
 print('Retired',amount,'allocated bytes; cleanup receipt queued',flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','retire']);p.add_argument('--watch',action='store_true');a=p.parse_args()
 s=json.loads(STATE.read_text());raw=Path(s['raw']);build=Path(s['build'])
 prepare(raw,build)if a.action=='prepare'else retire(raw,build,a.watch)
