"""Retire only pushed derived build/older raw, preserving replay archives."""
from pathlib import Path
import argparse,csv,gzip,json,shutil,subprocess,sys,time,zipfile
from retain import ROOT,HERE,STATE,replay
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table,table_rows
OLD=ROOT/'results/wk-framework-evolution-20261018T102848Z'
OLD_REPORT=ROOT/'experiments/eval/framework-evolution'

def published(directory):
 for p in [directory/'analysis.md',*directory.glob('*.csv')]:
  q=subprocess.run(['git','show','origin/main:'+str(p.relative_to(ROOT))],capture_output=True)
  if q.returncode or q.stdout!=p.read_bytes():return False
 return True

def allocated(path):
 files=[path]if path.is_file()else[p for p in path.rglob('*')if p.is_file()and not p.is_symlink()]
 return sum(p.stat().st_blocks*512 for p in files)

def main():
 p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','retire']);p.add_argument('--watch',action='store_true');a=p.parse_args()
 s=json.loads(STATE.read_text());raw=Path(s['raw']);build=Path(s['build'])
 if a.action=='prepare':
  assert published(OLD_REPORT);records=[]
  with zipfile.ZipFile(OLD/'replay-inputs.zip','a',zipfile.ZIP_DEFLATED,compresslevel=3)as z:
   existing=set(z.namelist())
   for p in sorted(OLD.rglob('*')):
    if not p.is_file()or p.name=='replay-inputs.zip':continue
    name='retired-raw/'+str(p.relative_to(OLD));data=p.read_bytes()
    if name in existing:assert z.read(name)==data
    else:z.writestr(name,data)
    records.append(dict(member=name,bytes=len(data)))
  with zipfile.ZipFile(OLD/'replay-inputs.zip')as z:
   for row in records:assert z.read(row['member'])==(OLD/row['member'].removeprefix('retired-raw/')).read_bytes()
  table(HERE,'older-raw-readback',records)
  selected=[build]+[p for p in sorted(OLD.iterdir())if p.name!='replay-inputs.zip']
  table(HERE,'retirement-plan',[dict(path=str(p.relative_to(ROOT)),allocated_regular_file_bytes=allocated(p),removed=False)for p in selected]);return
 if(HERE/'retirement.csv').exists():return
 while not(published(HERE)and published(OLD_REPORT)):
  if not a.watch:print('Evidence not pushed; keep build/raw');return
  time.sleep(30)
 records=table_rows(HERE,'retirement-plan')
 with zipfile.ZipFile(OLD/'replay-inputs.zip')as z:
  for r in table_rows(HERE,'older-raw-readback'):assert z.read(r['member'])==(OLD/r['member'].removeprefix('retired-raw/')).read_bytes()
 for r in records:
  p=ROOT/r['path'];assert p==build or p.parent==OLD
  assert allocated(p)==int(r['allocated_regular_file_bytes']),p
 for r in records:
  p=ROOT/r['path']
  if p.is_file()or p.is_symlink():p.unlink()
  else:shutil.rmtree(p)
  r['removed']=True
 table(HERE,'retirement',records);replay(raw)
 amount=sum(int(r['allocated_regular_file_bytes'])for r in records)
 sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked
 with locked(ROOT)as lock:
  p=HERE/'analysis.md';p.write_text(p.read_text()+f'\nAfter pushed analysis and CSV readback, [retirement](retirement.csv) removes {amount:,} allocated regular-file bytes of this owned build and older framework-evolution raw. All primary tables replay after deletion. Latest two full scoped payloads are framework-task-evolution and framework-task-crypto; older payloads remain ZIP-only. Canonical inputs and the active census remain untouched.\n')
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';lines=status.read_text().splitlines()
  for i,line in enumerate(lines):
   if line.startswith('Disk:'):lines[i]=f'Disk: [{amount:,} more allocated bytes removed](../eval/framework-task-crypto/retirement.csv) after pushed analysis/CSVs;all primary tables replay. One active WK census build under1GB;cache190/200GB,collector active. Latest two full scoped payloads:framework task evolution/task crypto;older raw ZIP-only. Canonical inputs andinherited2048-subprogram cap unchanged.'
  status.write_text('\n'.join(lines)+'\n')
  submit_locked(ROOT,lock,[str(p.relative_to(ROOT))for p in [HERE/'analysis.md',HERE/'retirement.csv',HERE/'independent-readback.csv',status]])
 s['phase']='result pushed; derived build and older raw retired; cleanup queued';STATE.write_text(json.dumps(s));print('Retired',amount,'allocated bytes',flush=True)

if __name__=='__main__':main()
