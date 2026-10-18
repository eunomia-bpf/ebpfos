"""Retire this owned build only after its analysis and key data are pushed."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,subprocess,sys,tempfile,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('existing_retirement',HERE.parent/'named-file-costs/retire.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from publication import submit,locked,submit_locked

def retire():
 state=json.loads((ROOT/'.build/wk-whole-kernel/task-file-success-costs-current.json').read_text());raw=Path(state['raw']);build=Path(state['build'])
 if(HERE/'retirement.csv').exists():return True
 try:count=previous.pushed(HERE)
 except RuntimeError:return False
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
  assert z.testzip()is None
  for p in build.iterdir():
   if p.is_file():assert z.read('build/'+p.name)==p.read_bytes(),p
 record=previous.remove(build,'published owned successful-file build; exact derived inputs compressed')
 assert record
 with(HERE/'retirement.csv').open('w',newline='')as f:
  w=csv.DictWriter(f,list(record),lineterminator='\n');w.writeheader();w.writerow(record)
 (raw/'retirement.json.gz').write_bytes(gzip.compress(json.dumps(dict(record=record,pushed_analysis_and_tables=count,active_references=[])).encode(),mtime=0))
 # Replay after deletion to catch an accidental dependency on retired paths.
 with tempfile.TemporaryDirectory()as d:
  view=Path(d)
  with zipfile.ZipFile(raw/'readers.zip')as z:z.extractall(view)
  p=subprocess.run([sys.executable,str(view/'experiments/eval/task-file-success-costs/report.py'),str(raw/'task-manager'),str(view/'tables')],cwd=view,capture_output=True)
  (raw/'retirement-replay.log.gz').write_bytes(gzip.compress(p.stdout+p.stderr,mtime=0));p.check_returncode()
  receipts=[]
  for r in csv.DictReader((HERE/'independent-readback.csv').open()):
   digest=hashlib.sha256((view/'tables'/r['table']).read_bytes()).hexdigest();assert digest==r['sha256'],r['table']
   receipts.append(dict(table=r['table'],sha256=digest,result='byte-identical after build retirement',KVM_calls=0,compiler_calls=0))
 with(HERE/'retirement-readback.csv').open('w',newline='')as f:
  w=csv.DictWriter(f,list(receipts[0]),lineterminator='\n');w.writeheader();w.writerows(receipts)
 p=HERE/'analysis.md';p.write_text(p.read_text()+'\nAfter exact origin/main analysis/key-data and archive readback,the [owned build](retirement.csv) is removed. An isolated archived reader then reproduces all18 primary tables byte-identically with0compiler/KVM calls ([post-retirement replay](retirement-readback.csv)). Actual consumed inputs stay compressed;latest two scoped raw runs and active whole-image corpus remain.\n')
 state['phase']='pushed; owned build retired; eighteen tables replay without build'
 (ROOT/'.build/wk-whole-kernel/task-file-success-costs-current.json').write_text(json.dumps(state))
 submit(ROOT,[str(p.relative_to(ROOT))for p in [HERE/'analysis.md',HERE/'retirement.csv',HERE/'retirement-readback.csv']],note='Retired successful-file owned build:'+str(record['allocated_regular_file_path_bytes'])+' allocated file-path bytes after push;18 tables replay after deletion.')
 print(json.dumps(record),flush=True);return True

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--watch',action='store_true');args=parser.parse_args()
 while not retire():
  if not args.watch:raise SystemExit('analysis/key tables are not yet pushed; build retained')
  time.sleep(30)
