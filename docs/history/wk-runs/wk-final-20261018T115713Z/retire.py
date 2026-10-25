"""Retire the completed census's rebuildable scratch only after publication."""
from pathlib import Path
import argparse,gzip,json,os,shutil,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
RAW=ROOT/'results/wk-open-image-20261018T032107Z'
BUILD=ROOT/'.build/wk-whole-kernel/wk-open-image-20261018T032107Z'
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table,table_rows

def allocated(path):
 files=[path]if path.is_file()else[p for p in path.rglob('*')if p.is_file()and not p.is_symlink()]
 return sum(p.stat().st_blocks*512 for p in files)

def producer_finished():
 state=json.loads((ROOT/'.build/wk-whole-kernel/open-image-current.json').read_text())
 assert state['raw']==str(RAW.relative_to(ROOT))
 assert json.loads(gzip.decompress((RAW/'result.json.gz').read_bytes()))['pending']==0
 try:os.kill(int(state['pid']),0)
 except ProcessLookupError:return
 raise RuntimeError('the census producer still runs')

def published(paths):
 for path in paths:
  q=subprocess.run(['git','show','origin/main:'+str(path.relative_to(ROOT))],capture_output=True)
  if q.returncode or q.stdout!=path.read_bytes():return False
 return True

def prepare():
 producer_finished()
 selected=[BUILD]+sorted((RAW/'batches').glob('*/load-objects'))
 selected.extend(sorted((RAW/'batches').glob('*/link/**/*.bc.gz')))
 selected=[p for p in selected if p.exists()and not p.is_symlink()]
 records=[dict(path=str(p.relative_to(ROOT)),allocated_regular_file_bytes=allocated(p),removed=False)for p in selected]
 retained=0;uncompressed=0;omitted=0
 archive=RAW/'final-derived-inputs.zip'
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=3)as z:
  for path in selected:
   files=[path]if path.is_file()else sorted(p for p in path.rglob('*')if p.is_file()and not p.is_symlink())
   for p in files:
    if p.is_relative_to(BUILD):
     # Full-image lowering intermediates are rebuilt from the committed pin
     # and borrowed canonical source, rather than copied into this archive.
     if p.suffix=='.bc' or p.name in ['vmlinux','bzImage']or p.suffix=='.btf':
      omitted+=1;continue
     name='build/'+str(p.relative_to(BUILD))
    else:name='raw/'+str(p.relative_to(RAW))
    z.write(p,name);retained+=1;uncompressed+=p.stat().st_size
 with zipfile.ZipFile(archive)as z:assert z.testzip()is None
 table(HERE,'retirement-plan',records)
 table(HERE,'archive-summary',[dict(retained_members=retained,uncompressed_bytes=uncompressed,archive_bytes=archive.stat().st_size,rebuildable_bitcode_intermediates_omitted=omitted,CRC_readback='pass',canonical_IR_BTF_images_copied=0)])
 print(json.dumps(dict(selected_paths=len(selected),retained_members=retained,allocated_path_bytes=sum(r['allocated_regular_file_bytes']for r in records))),flush=True)

def retire(watch):
 if(HERE/'retirement.csv').exists():return
 census=ROOT/'experiments/wk-whole-kernel/open-image'/RAW.name
 while True:
  paths=[HERE/'analysis.md',*HERE.glob('*.csv'),census/'analysis.md',census/'counts.csv',*census.glob('batch-*.csv'),*census.glob('rt-admitted-*.csv')]
  if published(paths):break
  if not watch:print('Final analysis/CSV not pushed; retain scratch');return
  time.sleep(30)
 producer_finished();records=table_rows(HERE,'retirement-plan')
 with zipfile.ZipFile(RAW/'final-derived-inputs.zip')as z:assert z.testzip()is None
 for row in records:
  p=ROOT/row['path']
  assert p==BUILD or p.is_relative_to(RAW/'batches')
  assert allocated(p)==int(row['allocated_regular_file_bytes']),p
 for row in records:
  p=ROOT/row['path']
  if p.is_file():p.unlink()
  else:shutil.rmtree(p)
  row['removed']=True
 table(HERE,'retirement',records)
 amount=sum(int(r['allocated_regular_file_bytes'])for r in records)
 sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked
 with locked(ROOT)as lock:
  p=HERE/'analysis.md';p.write_text(p.read_text()+f'\nAfter pushed final analysis and per-function CSV readback, [retirement](retirement.csv) removes {amount:,} allocated regular-file path bytes of this completed build, load objects and intermediate load units. This is not a net shared-disk reclamation claim. Exact small tools, source and metadata remain in the CRC-checked archive; the load-object directories were already empty after CAS-backed processing. Five omitted bitcode intermediates, including four large full-image lowering copies, are rebuildable from the committed compiler pin and borrowed canonical inputs. Final per-function units, objects, write authority and raw verifier receipts remain. Canonical IR, BTF and images are untouched.\n')
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';lines=status.read_text().splitlines()
  for i,line in enumerate(lines):
   if line.startswith('Disk:'):lines[i]=f'Disk: [completed census scratch retired](../../docs/history/wk-runs/{HERE.name}/retirement.csv):{amount:,} allocated path bytes after pushed analysis/CSVs;exact tools/load payloads compressed,no canonical copies. Cache190/200GB,collector active;two latest whole-image runs/scoped payloads retained.'
  status.write_text('\n'.join(lines)+'\n')
  submit_locked(ROOT,lock,[str(p.relative_to(ROOT))for p in [HERE/'analysis.md',HERE/'retirement.csv',status]])
 state=ROOT/'.build/wk-whole-kernel/open-image-current.json';s=json.loads(state.read_text());s['phase']='complete; final analysis pushed; rebuildable scratch retired';state.write_text(json.dumps(s))
 print('Retired',amount,'allocated path bytes',flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','retire']);p.add_argument('--watch',action='store_true');a=p.parse_args()
 prepare()if a.action=='prepare'else retire(a.watch)
