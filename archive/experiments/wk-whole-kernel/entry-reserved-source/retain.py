from pathlib import Path
import csv,gzip,hashlib,importlib.util,json,os,shutil,subprocess,sys,tempfile,zipfile
R=Path('/workspaces/repository');H=R/'archive/experiments/wk-whole-kernel/entry-reserved-source';s=json.loads((R/'.build/wk-whole-kernel/entry-reserved-source-current.json').read_text());raw=Path(s['raw']);entry=raw/'entry';build=Path(s['build'])
def sha(b):return hashlib.sha256(b).hexdigest()
def pack(p,x):p.write_bytes(gzip.compress(x if isinstance(x,bytes)else json.dumps(x).encode(),mtime=0))
def table(p,rows):
 with p.open('w')as f:w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert p.stat().st_size<=1000000

def command(label,args):
 q=subprocess.run(list(map(str,args)),cwd=R,capture_output=True);pack(raw/(label+'.gz'),dict(argv=list(map(str,args)),rc=q.returncode,stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace')));q.check_returncode();return q.stdout

if sys.argv[1]=='archive':
 inventory=[]
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  def add(p,name):
   data=p.read_bytes();z.writestr(name,data);inventory.append(dict(member=name,bytes=len(data),sha256=sha(data),borrowed_symlink=p.is_symlink()))
  for p in sorted(build.rglob('*')):
   if p.is_file()and '__pycache__'not in p.parts:add(p,'build/'+str(p.relative_to(build)))
  for p in sorted((entry/'artifacts').rglob('*')):
   if p.is_file():add(p,'artifacts/'+str(p.relative_to(raw)))
  for relative in ['archive/experiments/wk-whole-kernel/entry-reserved-source','experiments/wk-whole-kernel/ready-entry-round3']:
   for p in sorted((R/relative).glob('*')):
    if p.suffix in ['.py','.csv']:add(p,'repository/'+str(p.relative_to(R)))
  for n in ['report.py','verifier_diagnostics.py','retention.py','native_dependencies.py','publication.py','scheduler_kinds.py','linked_coverage.py']:
   p=R/'archive/experiments/wk-whole-kernel'/n;add(p,'repository/'+str(p.relative_to(R)))
  for p in sorted((H/'live').glob('*.csv')):add(p,'repository/'+str(p.relative_to(R)))
  add(Path(__file__),'readers/retain.py')
  add(H.parent/'entry-inline-source/run.py','repository/experiments/wk-whole-kernel/entry-inline-source/run.py')
  for p in sorted(entry.rglob('*')):
   if p.is_file():add(p,'raw/entry/'+str(p.relative_to(entry)))
  for name in ['selection.json.gz','geometry-screen.json.gz']:
   add(raw/name,'raw/'+name)
  # The previous borrowed SDK disappeared. Preserve the actual generic
  # library and the consumed repository headers,never an image/BTF/full IR.
  add(R/'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','support/libbpf.a')
  source=build/'entry/source/experiments/rt-live/function_entries.bpf.c'
  q=subprocess.run(['clang-18','-M','-target','bpf','-I'+str(R/'kernel/include/uapi'),'-I'+str(R/'kernel/tools/include'),'-I'+str(R/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu',str(source)],capture_output=True,check=True)
  import shlex
  dependencies=shlex.split(q.stdout.decode().replace('\\\n',' ').split(':',1)[1])
  for name in sorted(set(dependencies)):
   p=Path(name)
   if p.is_relative_to(R/'kernel'):add(p,'support/'+str(p.relative_to(R)))
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
  for row in inventory:assert sha(z.read(row['member']))==row['sha256']

 for offset in range(0,len(inventory),2000):table(H/('archive-readback.csv'if offset==0 else'archive-readback-'+str(offset//2000+1).zfill(2)+'.csv'),inventory[offset:offset+2000])
 pack(raw/'archive-summary.json.gz',dict(files=len(inventory),bytes=sum(r['bytes']for r in inventory),archive_bytes=(raw/'replay-inputs.zip').stat().st_size));print('archive',len(inventory),flush=True)

elif sys.argv[1]=='replay':
 rows=[]
 with tempfile.TemporaryDirectory(prefix='.readback-',dir=raw)as tmp:
  tmp=Path(tmp)
  with zipfile.ZipFile(raw/'replay-inputs.zip')as z:z.extractall(tmp)
  # Load the archived wrapper plus its archived shared reporter. Only the
  # committed CSV/canonical inventory locations resolve to the real repo.
  p=tmp/'repository/tools/eval/whole_image/entry-reserved-source/report.py';spec=importlib.util.spec_from_file_location('wave_replay',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.report.ROOT=R
  result=m.report.report(entry,tmp/'diagnostic-tables');pack(raw/'independent-diagnostic-replay.json.gz',result)
  for p in sorted((tmp/'diagnostic-tables').glob('*.csv')):
   assert p.read_bytes()==(H/p.name).read_bytes(),p.name
   rows.append(dict(scope='entry source/load diagnostics',table=p.name,bytes=p.stat().st_size,byte_identical=True))
  # Rebase host artifact locations only;the actual guest records do not change.
  replay=tmp/'entry-readback';shutil.copytree(tmp/'raw/entry',replay);(replay/'kvm').symlink_to('runtime',target_is_directory=True)
  if(replay/'artifacts').exists():shutil.rmtree(replay/'artifacts')
  path=replay/'runtime/input-files.json.gz';data=json.loads(gzip.decompress(path.read_bytes()))
  for k,v in data.items():
   if v.startswith(str(build)):data[k]=str(tmp/'build')+v.removeprefix(str(build))
  path.unlink();pack(path,data)
  ready=json.loads((tmp/'build/entry/ready.json').read_text())
  for r in ready:
   for k in ['object','fields']:r[k]=str(tmp/'build')+r[k].removeprefix(str(build))
  (tmp/'ready.json').write_text(json.dumps(ready));(replay/'current-functions.json.gz').unlink(missing_ok=True)
  command('independent-live-collector',['python3',tmp/'build/entry/source/experiments/rt-live/ondemand_collect.py','--run',replay,'--out',tmp/'live','--baseline',tmp/'build/entry/baseline.json','--prepared',tmp/'ready.json','--candidates',tmp/'build/entry/intake/manifest.json.gz','--busybox',tmp/'build/entry/busybox.csv'])
  for p in sorted((tmp/'live').glob('*.csv')):
   relocated=False
   if p.name=='load-refusals.csv':
    data=list(csv.DictReader(p.open()))
    for r in data:
     assert r['log'].startswith(str(replay));r['log']=str(entry)+r['log'].removeprefix(str(replay))
    table(p,data);relocated=True
   assert p.read_bytes()==(H/'live'/p.name).read_bytes(),p.name
   rows.append(dict(scope='native switched forced rollback',table=p.name,bytes=p.stat().st_size,byte_identical=True,host_log_prefix_rebased=relocated))
  command('independent-attribution-controls',['python3',tmp/'repository/experiments/wk-whole-kernel/ready-entry-round3/test_report.py'])
 for row in rows:row.setdefault('host_log_prefix_rebased',False)
 table(H/'independent-readback.csv',rows);print('replayed',len(rows),flush=True)
