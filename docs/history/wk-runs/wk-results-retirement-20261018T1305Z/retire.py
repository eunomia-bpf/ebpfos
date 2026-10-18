"""Retire inactive WK/handed-over EV payloads after their evidence push."""
from pathlib import Path
import csv,gzip,hashlib,json,os,shutil,subprocess,tarfile,time

ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
CURRENT=ROOT/'results/wk-open-image-20261018T032107Z'
AUDIT=CURRENT/'results-retirement-20261018T1305Z'
SOURCES={
 'wk-open-image-20261017T055349Z':[
  'docs/history/wk-runs/wk-open-image-completed-20261018',
  'experiments/wk-whole-kernel/open-image/wk-open-image-20261017T055349Z',
  'docs/history/wk-runs/wk-final-20261018T115713Z'],
 'wk-sched-compiler-refresh-20261017T043830Z':[
  'docs/history/wk-runs/wk-sched-compiler-refresh-20261017T043830Z'],
 'wk-busybox-open-scope-20261017T030348Z':[
  'docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result'],
 'wk-busybox-open-scope-20261017T062801Z':[
  'docs/history/wk-runs/wk-busybox-open-scope-20261017T062801Z-redirect'],
 'ev-eval-20261017-39':[
  'experiments/eval/'+s for s in ['coverage','overhead','switching','safety','usefulness']],
}

def table(name,rows):
 with (HERE/(name+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
  w.writeheader();w.writerows(rows)
 assert (HERE/(name+'.csv')).stat().st_size<=1_000_000

def git(*args):
 return subprocess.check_output(['git',*args],cwd=ROOT)

def inactive(roots):
 hits=[]
 for proc in Path('/proc').iterdir():
  if not proc.name.isdigit() or int(proc.name)==os.getpid():continue
  try:
   cmd=(proc/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
   # Search actual argv, cwd and open descriptors, not this audit's literals.
   for root in roots:
    if str(root) in cmd or str(root.relative_to(ROOT)) in cmd:hits.append((proc.name,cmd))
   for fd in [proc/'cwd',*(proc/'fd').iterdir()]:
    try:
     target=fd.resolve()
     if any(target==r or target.is_relative_to(r) for r in roots):hits.append((proc.name,str(fd),str(target)))
    except (OSError,RuntimeError):pass
  except (OSError,PermissionError):pass
 assert not hits,hits
 aliases=[]
 for parent,dirs,files in os.walk(ROOT/'.build',followlinks=False):
  for name in dirs+files:
   p=Path(parent)/name
   if p.is_symlink():
    t=p.resolve()
    if any(t==r or t.is_relative_to(r) for r in roots):aliases.append((str(p),str(t)))
 assert not aliases,aliases

def main():
 assert not (HERE/'retirement.csv').exists(),'Already retired'
 roots=[ROOT/'results'/name for name in SOURCES]
 state=json.loads((ROOT/'.build/wk-whole-kernel/open-image-current.json').read_text())
 assert ROOT/state['raw']==CURRENT
 assert all(r.is_dir()and not r.is_symlink() for r in roots)
 inactive(roots)
 AUDIT.mkdir(parents=True,exist_ok=True)
 endpoint=git('rev-parse','origin/main').decode().strip()
 published=[]
 for name,dirs in SOURCES.items():
  files=set()
  for d in dirs:
   directory=ROOT/d
   if name.startswith('ev-'):
    files.update(directory.glob('cohort-policy*.csv'))
    files.add(directory/'cohort-policy-analysis.md')
   else:
    files.update(directory.rglob('*.csv'))
    files.update(directory.rglob('*.md'))
  assert any(p.suffix=='.csv'for p in files)and any(p.suffix=='.md'for p in files)
  for p in sorted(files):
   rel=str(p.relative_to(ROOT));data=git('show',endpoint+':'+rel)
   assert data==p.read_bytes(),rel
   published.append(dict(raw=name,path=rel,endpoint=endpoint,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),pushed_readback='equal'))
 table('published-evidence',published)
 # Preserve exactly the old derived inputs used by the 32-regression comparison.
 final=ROOT/'docs/history/wk-runs/wk-final-20261018T115713Z'
 regressions=list(csv.DictReader((final/'regressions.csv').open()))
 assert len(regressions)==32
 old=roots[0];archive=AUDIT/'historical-metadata-and-regression-inputs.tar.gz'
 preserved=[]
 with tarfile.open(archive,'w:gz',compresslevel=6) as tar:
  for r in roots:
   # Compact terminal tables and identities only; no canonical assets/images.
   for p in sorted(r.glob('*.gz')):
    if p.is_symlink():continue
    if not(p.name.endswith(('.json.gz','.jsonl.gz','.tsv.gz','.py.gz'))):continue
    if p.stat().st_size>5_000_000:continue
    tar.add(p,arcname=str(p.relative_to(ROOT/'results')),recursive=False)
    preserved.append(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,role='historical terminal metadata'))
  for row in regressions:
   for folder,ext,kind in [('units','bc.gz','unit'),('objects','o.gz','object')]:
    p=old/folder/(row['id']+'.'+ext)
    expected=row['before_'+kind+'_sha256']
    data=gzip.decompress(p.read_bytes())
    assert hashlib.sha256(data).hexdigest()==expected,str(p)
    tar.add(p,arcname=str(p.relative_to(ROOT/'results')),recursive=False)
    preserved.append(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,role='exact regression '+kind))
 with tarfile.open(archive,'r:gz')as tar:
  for item in tar:
   data=tar.extractfile(item).read()
   original=ROOT/'results'/item.name
   assert data==original.read_bytes(),item.name
 table('preserved',preserved)
 # Check the entire old canonical-name table against the already-pushed match.
 matched={r['function']:r for p in sorted(final.glob('matched-functions-*.csv'))for r in csv.DictReader(p.open())}
 oldrows={json.loads(line)['function']:json.loads(line)for line in gzip.open(old/'per-function.jsonl.gz','rt')}
 assert len(matched)==20965
 for name,row in matched.items():
  before=oldrows[name]
  assert int(before['compiled'])==int(row['before_compiled']),name
  assert before['own_body_verdict']==row['before_own'],name
 table('readback',[dict(canonical_functions=len(matched),regression_inputs=64,archive_members=len(preserved),archive_bytes=archive.stat().st_size,archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),archive_readback='byte equal',active_commands_or_fds=0,build_aliases=0,canonical_assets_copied=0,new_compiler_calls=0,new_KVM_calls=0)])
 inventory=[];plan=[]
 for root in roots:
  entries=[];links=0
  for parent,dirs,files in os.walk(root,followlinks=False):
   for name in dirs+files:
    p=Path(parent)/name;s=p.lstat()
    if p.is_symlink():links+=1
    elif p.is_file():entries.append((str(p.relative_to(ROOT)),s.st_size,s.st_blocks*512,s.st_nlink))
  inventory.extend(entries)
  plan.append(dict(path=str(root.relative_to(ROOT)),regular_files=len(entries),symlinks=links,logical_bytes=sum(r[1]for r in entries),allocated_regular_file_path_bytes=sum(r[2]for r in entries),removed=False))
 with gzip.open(AUDIT/'inventory.json.gz','wt')as f:json.dump(inventory,f)
 plan.sort(key=lambda r:int(r['allocated_regular_file_path_bytes']),reverse=True)
 table('plan',plan)
 inactive(roots)
 for row in plan:
  shutil.rmtree(ROOT/row['path'])
  row['removed']=not(ROOT/row['path']).exists()
 table('retirement',plan)
 with gzip.open(AUDIT/'receipt.json.gz','wt')as f:
  json.dump(dict(endpoint=endpoint,time_UTC=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),retirement=plan),f)
 print(json.dumps(dict(removed_roots=len(plan),allocated_path_bytes=sum(r['allocated_regular_file_path_bytes']for r in plan),preserved_bytes=archive.stat().st_size,evidence_files=len(published),raw_audit=str(AUDIT.relative_to(ROOT)))))

if __name__=='__main__':main()
