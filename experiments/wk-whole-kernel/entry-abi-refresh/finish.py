#!/usr/bin/env python3
"""Publish compressed replay before retiring this scoped build and older raw."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,shutil,subprocess,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/entry-abi-refresh-current.json'
def table(name,rows):
 with(HERE/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000
def published(directory):
 for p in [directory/'analysis.md',*directory.rglob('*.csv')]:
  assert subprocess.check_output(['git','show','origin/main:'+str(p.relative_to(ROOT))],cwd=ROOT)==p.read_bytes(),p
def archive(s,raw,build):
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  for p in sorted(build.rglob('*')):
   if not p.is_file()or '__pycache__'in p.parts:continue
   assert p.name not in ['vmlinux','bzImage'];z.write(p,str(p.relative_to(build)))
  for p in HERE.glob('*.py'):z.write(p,'readers/'+p.name)
  for p in (HERE/'live').glob('*.csv'):z.write(p,'published-live/'+p.name)
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:assert z.testzip()is None;members=len(z.namelist())
 table('archive-readback',[dict(check='complete scoped inputs and tools compressed CRC readback',passed=True,members=members,new_KVM_calls=0)])
 print(json.dumps(dict(members=members)))
def retire(s,raw,build):
 published(HERE);old=ROOT/'experiments/eval/sqlite-agent-loop';published(old)
 older=ROOT/'results/wk-sqlite-agent-20261017T231554Z'
 # Reproduce every old primary table before raw becomes third-oldest.
 with tempfile.TemporaryDirectory(prefix='wk-agent-retirement-')as directory:
  work=Path(directory)
  with zipfile.ZipFile(older/'replay-inputs.zip')as z:
   p=work/'reader.py';p.write_bytes(z.read('published-source/experiments/eval/sqlite-agent-loop/report.py'))
  spec=importlib.util.spec_from_file_location('older_agent_reader',p);reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);out=work/'tables';out.mkdir();reader.HERE=out;reader.report(older)
  tables=list(out.glob('*.csv'));assert len(tables)==30
  for p in tables:assert p.read_bytes()==(old/p.name).read_bytes(),p
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:assert z.testzip()is None
 removed=[]
 for p in [build,older]:
  assert p in [ROOT/'.build/wk-entry-abi-refresh-current',ROOT/'results/wk-sqlite-agent-20261017T231554Z']and not p.is_symlink()
  size=sum(q.stat().st_blocks*512 for q in p.rglob('*')if q.is_file()and not q.is_symlink());shutil.rmtree(p);removed.append(dict(path=str(p.relative_to(ROOT)),allocated_regular_bytes=size,reason='analysis/CSV pushed; compressed replay and primary table readback passed'))
 # Both the verifier reader and the headline checks use retained evidence.
 expected={p.name:p.read_bytes()for p in HERE.glob('*.csv')}
 spec=importlib.util.spec_from_file_location('retired_variant_reader',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(raw)
 for p in HERE.glob('*.csv'):
  if p.name in expected:assert p.read_bytes()==expected[p.name],p
 packed=[]
 for p in sorted(raw.rglob('*')):
  if not p.is_file()or p.is_symlink()or p.suffix in ['.gz','.zip']:continue
  data=p.read_bytes();target=p.with_name(p.name+'.gz');target.write_bytes(gzip.compress(data,mtime=0));assert gzip.decompress(target.read_bytes())==data;p.unlink();packed.append(dict(path=str(p.relative_to(raw)),source_bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),readback_equal=True))
 table('compression-readback',packed);table('retirement',removed);table('post-retirement-readback',[dict(check='old primary application tables replayed before deletion',tables=30,passed=True,new_KVM_calls=0),dict(check='source closure and entry verdicts replay after build deletion',tables=len(expected),passed=True,new_KVM_calls=0)])
 s.update(phase='published five links; owned build and older raw retired',removed_allocated_regular_bytes=sum(r['allocated_regular_bytes']for r in removed),latest_full_scoped_raws=[str(raw.relative_to(ROOT)),'results/wk-caller-inputs-20261018T001502Z']);STATE.write_text(json.dumps(s));print(json.dumps(dict(removed=removed,compressed_files=len(packed))))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['archive','retire']);a=p.parse_args();s=json.loads(STATE.read_text());{'archive':archive,'retire':retire}[a.step](s,Path(s['raw']),Path(s['build']))
