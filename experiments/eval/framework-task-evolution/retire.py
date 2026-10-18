"""Retire this study's build and the older framework measurement raw after push."""
from pathlib import Path
import argparse,csv,gzip,json,shutil,subprocess,sys,time,zipfile
from retain import ROOT,HERE,STATE,digest,table,replay
OLD=ROOT/'results/wk-framework-measurement-20261018T095546Z'
OLD_REPORT=ROOT/'experiments/eval/framework-measurement'
def published(directory):
 for p in [directory/'analysis.md',*directory.glob('*.csv')]:
  q=subprocess.run(['git','show','origin/main:'+str(p.relative_to(ROOT))],capture_output=True)
  if q.returncode or q.stdout!=p.read_bytes():return False
 return True
def allocated(path):
 files=[path]if path.is_file()else[p for p in path.rglob('*')if p.is_file()and not p.is_symlink()]
 return sum(p.stat().st_blocks*512 for p in files)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','retire']);p.add_argument('--watch',action='store_true');a=p.parse_args()
 s=json.loads(STATE.read_text());raw=Path(s['raw']);build=Path(s['build'])
 if a.action=='prepare':
  assert published(OLD_REPORT);records=[]
  with zipfile.ZipFile(OLD/'replay-inputs.zip','a',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
   existing=set(z.namelist())
   for p in sorted(OLD.rglob('*')):
    if not p.is_file()or p.name=='replay-inputs.zip':continue
    member='retired-raw/'+str(p.relative_to(OLD));data=p.read_bytes()
    if member in existing:assert z.read(member)==data
    else:z.writestr(member,data)
    records.append(dict(member=member,bytes=len(data),sha256=digest(data)))
  with zipfile.ZipFile(OLD/'replay-inputs.zip')as z:
   for r in records:assert digest(z.read(r['member']))==r['sha256']
  table(HERE/'older-raw-readback.csv',records)
  selected=[build]+[p for p in sorted(OLD.iterdir())if p.name!='replay-inputs.zip']
  table(HERE/'retirement-plan.csv',[dict(path=str(p.relative_to(ROOT)),allocated_regular_file_bytes=allocated(p),removed=False)for p in selected]);return
 if(HERE/'retirement.csv').exists():return
 while not(published(HERE)and published(OLD_REPORT)):
  if not a.watch:print('Evidence pending; build/raw retained');return
  time.sleep(30)
 rows=list(csv.DictReader((HERE/'retirement-plan.csv').open()))
 with zipfile.ZipFile(OLD/'replay-inputs.zip')as z:
  for r in csv.DictReader((HERE/'older-raw-readback.csv').open()):assert digest(z.read(r['member']))==r['sha256']
 for row in rows:
  p=ROOT/row['path'];assert p==build or p.parent==OLD
  assert allocated(p)==int(row['allocated_regular_file_bytes']),p
 for row in rows:
  p=ROOT/row['path']
  if p.is_file()or p.is_symlink():p.unlink()
  else:shutil.rmtree(p)
  row['removed']=True
 table(HERE/'retirement.csv',rows);replay(raw)
 amount=sum(int(r['allocated_regular_file_bytes'])for r in rows)
 p=HERE/'analysis.md';p.write_text(p.read_text()+f'\nAfter pushed analysis/key CSV readback,[retirement](retirement.csv) removes{amount:,} allocated regular-file bytes of this owned build andolder framework measurement raw payload. All primary tables replay after deletion. Latest two full scoped payloads areframework evolution/framework task evolution;older scoped raw isZIP-only. Active census andcanonical inputs areuntouched.\n')
 s['phase']='result pushed; build and older raw retired; cleanup queued';STATE.write_text(json.dumps(s))
 sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import submit
 submit(ROOT,[str(p.relative_to(ROOT))for p in [HERE/'analysis.md',HERE/'retirement.csv',HERE/'independent-readback.csv']]);print('Retired',amount,'allocated bytes',flush=True)
if __name__=='__main__':main()
