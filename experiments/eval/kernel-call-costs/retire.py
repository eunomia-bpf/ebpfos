"""Retire this closed build and older scoped payload after result publication."""
from pathlib import Path
import csv,gzip,hashlib,json,shutil,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));from retain import replay,table,digest
def published(directory):
 for p in [directory/'analysis.md',*directory.glob('*.csv')]:
  q=subprocess.run(['git','show','origin/main:'+str(p.relative_to(ROOT))],capture_output=True)
  assert q.returncode==0 and q.stdout==p.read_bytes(),p
def allocated(path):
 files=[path]if path.is_file()else[p for p in path.rglob('*')if p.is_file()and not p.is_symlink()]
 return sum(p.stat().st_blocks*512 for p in files)
def main():
 state=ROOT/'.build/wk-whole-kernel/kernel-call-costs-current.json';s=json.loads(state.read_text());build=Path(s['build']);raw=Path(s['raw'])
 if(HERE/'retirement.csv').exists():return
 old=ROOT/'results/wk-crypto-cost-aware-20261018T083725Z';old_report=ROOT/'experiments/eval/crypto-cost-aware'
 published(HERE);published(old_report)
 # The final object and original small extracted root are both retained.
 additions=[]
 with zipfile.ZipFile(raw/'replay-inputs.zip','a',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for p in sorted((build/'entry/intake').rglob('*')):
   if p.is_file():
    member='build/'+str(p.relative_to(build));data=p.read_bytes();z.writestr(member,data)
    assert z.read(member)==data;additions.append(dict(member=member,bytes=len(data),sha256=digest(data)))
 table(HERE/'archive-readback-tail.csv',additions)
 old_members=[]
 with zipfile.ZipFile(old/'replay-inputs.zip','a',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  existing=set(z.namelist())
  for p in sorted(old.rglob('*')):
   if not p.is_file()or p.name=='replay-inputs.zip':continue
   member='retired-raw/'+str(p.relative_to(old));data=p.read_bytes()
   if member in existing:assert z.read(member)==data
   else:z.writestr(member,data)
   old_members.append(dict(member=member,bytes=len(data),sha256=digest(data)))
 with zipfile.ZipFile(old/'replay-inputs.zip')as z:
  for r in old_members:assert digest(z.read(r['member']))==r['sha256']
 table(HERE/'older-raw-readback.csv',old_members)
 selected=[build]+[p for p in sorted(old.iterdir())if p.name!='replay-inputs.zip'];removed=[]
 for p in selected:
  assert p==build or p.parent==old
  removed.append(dict(path=str(p.relative_to(ROOT)),allocated_regular_file_bytes=allocated(p),removed=True))
  if p.is_file()or p.is_symlink():p.unlink()
  else:shutil.rmtree(p)
 table(HERE/'retirement.csv',removed);replay(raw)
 amount=sum(r['allocated_regular_file_bytes']for r in removed)
 p=HERE/'analysis.md';p.write_text(p.read_text()+f'\nAfter pushed analysis andkey CSV readback,[retirement](retirement.csv) removes{amount:,} allocated regular-file bytes of this closed build andolder cost-aware raw payload. Both original extracted root andfinal compiled object remain compressed;all17 primary tables replay after deletion. Latest two full scoped payloads arenamed measurement/kernel-call cost;older scoped raw isZIP-only. Active census/canonical inputs areuntouched.\n')
 s['phase']='result pushed; closed build and older scoped payload retired; cleanup queued';state.write_text(json.dumps(s))
 sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import submit
 submit(ROOT,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()and p.suffix in ['.csv','.md','.py']]);print('Retired',amount,'allocated bytes',flush=True)
if __name__=='__main__':main()
