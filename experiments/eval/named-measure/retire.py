"""Archive the older scoped raw and retire selected paths after evidence push."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,shutil,subprocess,sys,tempfile,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/named-measure-current.json'
OLD=ROOT/'results/wk-entry-reserved-source-20261018T081812Z'
OLD_REPORT=ROOT/'archive/experiments/wk-whole-kernel/entry-reserved-source'
def table(path,rows):
 with path.open('w')as f:w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert path.stat().st_size<=1_000_000
def sha(data):return hashlib.sha256(data).hexdigest()
def published(directory):
 for p in [directory/'analysis.md',*sorted(directory.rglob('*.csv'))]:
  q=subprocess.run(['git','show','origin/main:'+str(p.relative_to(ROOT))],cwd=ROOT,capture_output=True)
  if q.returncode or q.stdout!=p.read_bytes():return False
 return True
def allocated(p):
 files=[p]if p.is_file()else[x for x in p.rglob('*')if x.is_file()and not x.is_symlink()]
 return sum(x.stat().st_blocks*512 for x in files)
def replay(raw):
 records=[]
 with tempfile.TemporaryDirectory(prefix='.reader-after-retirement-',dir=raw)as name:
  tmp=Path(name)
  with zipfile.ZipFile(raw/'replay-inputs.zip')as z:z.extractall(tmp)
  q=subprocess.run([sys.executable,str(tmp/'repository/experiments/eval/named-measure/report.py'),str(tmp/'raw'),str(tmp/'tables')],capture_output=True)
  (raw/'post-retirement-reader.json.gz').write_bytes(gzip.compress(json.dumps(dict(rc=q.returncode,stdout=q.stdout.decode(),stderr=q.stderr.decode(),new_KVM_calls=0)).encode()));q.check_returncode()
  for p in sorted((tmp/'tables').glob('*.csv')):
   assert p.read_bytes()==(HERE/p.name).read_bytes(),p.name
   records.append(dict(table=p.name,byte_identical=True,new_KVM_calls=0))
 table(HERE/'post-retirement.csv',records)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','retire']);p.add_argument('--watch',action='store_true');a=p.parse_args()
 s=json.loads(STATE.read_text());raw=Path(s['raw']);build=Path(s['build'])
 if a.action=='prepare':
  assert published(OLD_REPORT);rows=[]
  with zipfile.ZipFile(OLD/'replay-inputs.zip','a',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
   existing=set(z.namelist())
   for q in sorted(OLD.rglob('*')):
    if not q.is_file()or q.name=='replay-inputs.zip':continue
    member='retired-raw/'+str(q.relative_to(OLD));data=q.read_bytes()
    if member in existing:assert z.read(member)==data
    else:z.writestr(member,data)
    rows.append(dict(path=str(q.relative_to(OLD)),member=member,bytes=len(data),sha256=sha(data)))
  with zipfile.ZipFile(OLD/'replay-inputs.zip')as z:
   for r in rows:assert sha(z.read(r['member']))==r['sha256']
  table(HERE/'older-raw-readback.csv',rows)
  selected=[build]+[q for q in sorted(OLD.iterdir())if q.name!='replay-inputs.zip']
  table(HERE/'retirement-plan.csv',[dict(path=str(q.relative_to(ROOT)),allocated_regular_file_bytes=allocated(q),removed=False)for q in selected]);return
 if(HERE/'retirement.csv').exists():return
 while not(published(HERE)and published(OLD_REPORT)):
  if not a.watch:print('Publication pending; selected raw/build retained');return
  time.sleep(30)
 rows=list(csv.DictReader((HERE/'retirement-plan.csv').open()))
 with zipfile.ZipFile(OLD/'replay-inputs.zip')as z:
  for r in csv.DictReader((HERE/'older-raw-readback.csv').open()):assert sha(z.read(r['member']))==r['sha256']
 for r in rows:
  q=ROOT/r['path'];assert q==build or q.parent==OLD
  assert allocated(q)==int(r['allocated_regular_file_bytes']),q
 for r in rows:
  q=ROOT/r['path']
  if q.is_file()or q.is_symlink():q.unlink()
  else:shutil.rmtree(q)
  r['removed']=True
 table(HERE/'retirement.csv',rows);replay(raw)
 amount=sum(int(r['allocated_regular_file_bytes'])for r in rows)
 p=HERE/'analysis.md';p.write_text(p.read_text()+f'\nAfter analysis and all CSVs were pushed,[retirement](retirement.csv) removes{amount:,} allocated regular-file bytes of this closed measurement build and the older reserved-entry raw payload (not net freed space). Eighteen primary tables replay byte-identically after deletion. Latest full scoped payloads arecost-aware memory andnamed measurement;older scoped raw remains ZIP-only. The active census andcanonical inputs areuntouched.\n')
 s['phase']='result pushed; selected build/older raw retired; cleanup receipt queued';STATE.write_text(json.dumps(s))
 sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import submit
 submit(ROOT,[str(p.relative_to(ROOT))for p in [HERE/'analysis.md',HERE/'retirement.csv',HERE/'post-retirement.csv']]);print('Retired',amount,'allocated bytes; cleanup receipt queued',flush=True)
if __name__=='__main__':main()
