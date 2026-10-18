#!/usr/bin/env python3
"""Archive this scoped tool closure; retire only pushed WK rebuildables."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,shutil,subprocess,tempfile,zipfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
STATE=ROOT/'.build/wk-whole-kernel/caller-input-current.json'

def table(name,data):
 with(HERE/(name+'.csv')).open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000
def published(directory):
 for p in [directory/'analysis.md',*directory.rglob('*.csv')]:
  assert subprocess.check_output(['git','show','origin/main:'+str(p.relative_to(ROOT))],cwd=ROOT)==p.read_bytes(),p

def archive(s,raw,build):
 entry=build/'entry';destination=raw/'entry/replay-inputs.zip'
 with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED)as z:
  for p in sorted((entry/'source').rglob('*')):
   if p.is_file()and '__pycache__'not in p.parts:z.write(p,'source/'+str(p.relative_to(entry/'source')))
  for p in sorted((entry/'tools').iterdir()):
   assert p.is_file();z.write(p,'tools/'+p.name)
  for directory in ['prepared','runtime','runtime-before-driver']:
   for p in sorted((entry/directory).rglob('*')):
    if not p.is_file()or p.is_symlink():continue
    if p.suffix in ['.json','.o','.tsv']or p.name in ['component-final.bc','controller','manager.o']:
     assert p.name not in ['vmlinux','bzImage'];z.write(p,str(p.relative_to(entry)))
  for name in ['offers.csv','ready.json','baseline.json','runtime-inputs.json','busybox.csv']:
   z.write(entry/name,name)
  for p in HERE.glob('*.py'):z.write(p,'readers/'+p.name)
  for p in (HERE/'live').glob('*.csv'):z.write(p,'published-live/'+p.name)
  sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07'
  for name,path in [('libbpf.a',sdk/'libbpf/libbpf.a'),('field_authority.o',sdk/'tools/field_authority.o'),('field_authority_load.o',sdk/'tools/field_authority_load.o')]:z.write(path,'link/'+name)
  rt=ROOT/'.build/rt-whole-scheduler-20261016-01/image-intake'
  for name in ['native.def','fields.tsv','candidate-providers.json.gz']:z.write(rt/name,'boundary/'+name)
 with zipfile.ZipFile(destination)as z:assert z.testzip()is None;members=len(z.namelist())
 # Final raw table and runtime source/object closure exist before build retirement.
 table('archive-readback',[dict(check='compressed scoped entry source/tools/objects CRC',members=members,passed=True,new_KVM_calls=0)])
 print(json.dumps(dict(archive=str(destination),members=members)))

def retire(s,raw,build):
 older=ROOT/'results/wk-loaded-scalar-20261017T225617Z'
 published(HERE);published(ROOT/'experiments/eval/loaded-scalar-specialization')
 with zipfile.ZipFile(raw/'entry/replay-inputs.zip')as z:assert z.testzip()is None
 # Re-open all 16 older primary tables before deleting the third completed raw.
 with tempfile.TemporaryDirectory(prefix='wk-old-readback-')as folder:
  folder=Path(folder);oldraw=older
  with zipfile.ZipFile(oldraw/'replay-inputs.zip')as z:
   p=folder/'reader.py';p.write_bytes(z.read('published-source/experiments/eval/loaded-scalar-specialization/report.py'))
  spec=importlib.util.spec_from_file_location('old_readback',p);reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
  out=folder/'tables';out.mkdir();reader.HERE=out;reader.report(oldraw)
  data=list(out.glob('*.csv'));assert len(data)==16
  for p in data:assert p.read_bytes()==(ROOT/'experiments/eval/loaded-scalar-specialization'/p.name).read_bytes(),p
 expected={p.name:p.read_bytes()for p in HERE.glob('*.csv')}
 removed=[]
 for p in [build,older]:
  assert p in [ROOT/'.build/wk-caller-input-current',ROOT/'results/wk-loaded-scalar-20261017T225617Z']and not p.is_symlink()
  size=sum(q.stat().st_blocks*512 for q in p.rglob('*')if q.is_file()and not q.is_symlink())
  shutil.rmtree(p);removed.append(dict(path=str(p.relative_to(ROOT)),allocated_regular_bytes=size,reason='analysis/CSV pushed; compressed inputs and primary tables replayed'))
 # Readers must reproduce actual KVM tables after all intermediate units go.
 import sys
 sys.path.insert(0,str(HERE.parent))
 for name in ['report','entry_report']:
  path=HERE/(name+'.py');spec=importlib.util.spec_from_file_location('caller_retired_'+name,path);reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
  if name=='report':reader.main()
  else:reader.report(raw)
 for p in HERE.glob('*.csv'):
  if p.name in expected:assert p.read_bytes()==expected[p.name],p
 table('retirement',removed);table('post-retirement-readback',[dict(check='source and actual entry KVM table readers after build deletion',passed=True,new_KVM_calls=0),dict(check='older primary tables replayed before raw deletion',passed=True,new_KVM_calls=0)])
 s.update(phase='source and entry results published; owned build retired',removed_allocated_regular_bytes=sum(r['allocated_regular_bytes']for r in removed),latest_full_scoped_raws=[str(raw.relative_to(ROOT)),'results/wk-sqlite-agent-20261017T231554Z']);STATE.write_text(json.dumps(s));print(json.dumps(dict(removed=removed)))

def compress(s,raw,build):
 for p in [HERE/'analysis.md',HERE/'entry-first-stops.csv',HERE/'entry-loads.csv']:
  assert subprocess.check_output(['git','show','origin/main:'+str(p.relative_to(ROOT))],cwd=ROOT)==p.read_bytes(),p
 records=[]
 for p in sorted(raw.rglob('*')):
  if not p.is_file()or p.is_symlink()or p.suffix in ['.gz','.zip']:continue
  data=p.read_bytes();target=p.with_name(p.name+'.gz');packed=gzip.compress(data,mtime=0)
  if target.exists():assert gzip.decompress(target.read_bytes())==data
  else:target.write_bytes(packed)
  assert gzip.decompress(target.read_bytes())==data
  records.append(dict(path=str(p.relative_to(raw)),source_bytes=len(data),compressed_bytes=target.stat().st_size,sha256=hashlib.sha256(data).hexdigest(),readback_equal=True))
  p.unlink()
 table('compression-readback',records);print(json.dumps(dict(compressed_files=len(records),source_bytes=sum(r['source_bytes']for r in records))))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['archive','retire','compress']);a=p.parse_args();s=json.loads(STATE.read_text());raw=Path(s['raw']);build=Path(s['build'])
 {'archive':archive,'retire':retire,'compress':compress}[a.step](s,raw,build)
