"""Retire pushed inactive raw and the published, archived owned build."""
from pathlib import Path
import argparse,csv,gzip,json,os,shutil,stat,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from publication import git,submit,locked,submit_locked

def references(directory):
 needle=str(directory).encode();found=[]
 for process in Path('/proc').iterdir():
  if not process.name.isdigit()or int(process.name)==os.getpid():continue
  try:
   if needle in(process/'cmdline').read_bytes():found.append(process.name+':argv')
   for link in [process/'cwd',*(process/'fd').iterdir()]:
    try:
     target=str(link.readlink())
     if target==str(directory)or target.startswith(str(directory)+'/'):found.append(process.name+':'+link.name)
    except OSError:pass
  except OSError:pass
 return found

def pushed(directory):
 paths=[directory/'analysis.md',*sorted(directory.glob('*.csv'))]
 for p in paths:
  if git(ROOT,'show','origin/main:'+str(p.relative_to(ROOT)))!=p.read_bytes():
   raise RuntimeError('analysis/key data not yet pushed: '+str(p))
 return len(paths)

def remove(directory,kind):
 if not directory.is_dir():return None
 if directory.is_symlink():raise RuntimeError('never retire a borrowed alias')
 active=references(directory)
 if active:raise RuntimeError('keep active inputs: '+str(active))
 files=[p for p in directory.rglob('*')if stat.S_ISREG(p.lstat().st_mode)]
 record=dict(path=str(directory.relative_to(ROOT)),kind=kind,
             regular_files=len(files),allocated_regular_file_path_bytes=sum(p.lstat().st_blocks*512 for p in files),
             scope='allocated path bytes,not unique storage or net reclamation')
 shutil.rmtree(directory);return record

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--old-only',action='store_true');args=parser.parse_args()
 state=json.loads((ROOT/'.build/wk-whole-kernel/named-file-costs-current.json').read_text());raw=Path(state['raw']);records=[]
 (raw/'retirement-helper.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 if args.old_only:
  source=ROOT/'archive/experiments/eval/framework-task-resident-cost';checked=pushed(source)
  old=ROOT/'results/wk-framework-task-resident-cost-20261018T123622Z'
  record=remove(old,'older published full scoped raw')
  if record:records.append(record)
  prefix='older-raw-retirement'
  analysis=source/'analysis.md';text=analysis.read_text();text+='\nThe later [named file-cost retirement](../named-file-costs/older-raw-retirement.csv) removes this now-older raw after exact origin/main analysis/key CSV readback. The latest two WK scoped raw payloads remain resident-evolution andnamed-file-costs;the active whole-image corpus andborrowed images stay in place.\n';analysis.write_text(text)
 else:
  checked=pushed(HERE)
  with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
   assert z.testzip()is None
   for name in z.namelist():
    if name.startswith('build/'):assert z.read(name)==(Path(state['build'])/name[6:]).read_bytes(),name
  record=remove(Path(state['build']),'published rebuildable owned build')
  if record:records.append(record)
  prefix='retirement';analysis=HERE/'analysis.md';analysis.write_text(analysis.read_text()+'\nAfter exact origin/main analysis/key CSV andarchive readback,[retirement](retirement.csv) removes this owned build. Actual consumed inputs/readers stay compressed;rebuildable intermediate IR isremoved. The two newest scoped raw payloads andactive census remain.\n')
  state['phase']='pushed; owned build retired; exact consumed inputs compressed'
  (ROOT/'.build/wk-whole-kernel/named-file-costs-current.json').write_text(json.dumps(state))
 if records:
  with(HERE/(prefix+'.csv')).open('w',newline='')as f:
   w=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n');w.writeheader();w.writerows(records)
  (raw/(prefix+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(records=records,pushed_analysis_and_tables=checked,active_references=[])).encode(),mtime=0))
  paths=[str(analysis.relative_to(ROOT)),str((HERE/(prefix+'.csv')).relative_to(ROOT))]
  note='Retired WK '+prefix+': '+str(sum(r['allocated_regular_file_path_bytes']for r in records))+' allocated path bytes; active canonical inputs retained.'
  if not args.old_only:
   with locked(ROOT)as lock:
    status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text()
    text=text.replace('one50MB build awaits pushed cost tables.',
        'named-file build retired'+str(record['allocated_regular_file_path_bytes'])+'allocated path bytes after push.')
    status.write_text(text);paths.append(str(status.relative_to(ROOT)))
    submit_locked(ROOT,lock,paths,note=note)
  else:submit(ROOT,paths,note=note)
 print(json.dumps(records))

if __name__=='__main__':main()
