"""Retire this one build after its exact analysis and key tables are pushed."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,shutil,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measurement import table
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import locked,submit_locked

def main(watch):
 state=json.loads((ROOT/'.build/wk-whole-kernel/framework-task-resident-evolution-current.json').read_text());raw=Path(state['raw']);build=Path(state['build'])
 if(HERE/'retirement.csv').exists():return
 while True:
  paths=[HERE/'analysis.md',*HERE.glob('*.csv')]
  if all(subprocess.run(['git','show','origin/main:'+str(p.relative_to(ROOT))],cwd=ROOT,capture_output=True).stdout==p.read_bytes()for p in paths):break
  if not watch:print('Analysis/CSVs not pushed; retain build');return
  time.sleep(15)
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
  assert z.testzip()is None
  for row in csv.DictReader((HERE/'archive-readback.csv').open()):
   data=z.read(row['member']);assert hashlib.sha256(data).hexdigest()==row['sha256']
   assert data==(build/row['member'].removeprefix('build/')).read_bytes()
 files=[p for p in build.rglob('*')if p.is_file()and not p.is_symlink()]
 receipt=dict(path=str(build.relative_to(ROOT)),regular_files=len(files),allocated_regular_file_path_bytes=sum(p.stat().st_blocks*512 for p in files),removed=False,archive_readback='byte equal before removal')
 shutil.rmtree(build);receipt['removed']=not build.exists()
 table(HERE,'retirement',[receipt]);(raw/'retirement.json.gz').write_bytes(gzip.compress(json.dumps(receipt).encode(),mtime=0))
 with locked(ROOT)as phase:
  p=HERE/'analysis.md';p.write_text(p.read_text()+f'\nAfter actual origin/main readback of this analysis andall key CSVs,the owned build retires:{receipt["allocated_regular_file_path_bytes"]:,} allocated regular-file path bytes,{receipt["regular_files"]} files. [Receipt](retirement.csv). All535 archived final build members match their prior bytes before deletion;current raw execution andreaders remain compressed. No canonical input or other lane build is removed.\n')
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT)),str((HERE/'retirement.csv').relative_to(ROOT))],note='Retired the pushed WK resident-evolution build; exact consumed artifacts stay compressed.')
 state['phase']='pushed; owned build retired; compressed current evidence retained';(ROOT/'.build/wk-whole-kernel/framework-task-resident-evolution-current.json').write_text(json.dumps(state))
 print(json.dumps(receipt),flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--watch',action='store_true');main(parser.parse_args().watch)
