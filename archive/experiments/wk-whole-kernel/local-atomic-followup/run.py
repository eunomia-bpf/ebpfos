#!/usr/bin/env python3
"""Apply the retained local-atomic analyzer to later census authority failures.

The source units and load objects are unchanged. Only source-derived writes
absent from the existing image and local authority tables may be added.
"""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/'local-atomic-authority'
STATE=ROOT/'.build/wk-whole-kernel/local-atomic-followup-current.json'
BUILD=ROOT/'.build/wk-whole-kernel/scoped/local-atomic-followup'
ARCHIVE=ROOT/'results/wk-local-atomic-authority-20261018T050307Z/replay-inputs.zip'

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['prepare','verify','report']);a=p.parse_args()
 base=load('retained_authority_run',PRIOR/'run.py');base.HERE=HERE;base.BUILD=BUILD;base.STATE=STATE
 if a.step=='prepare':
  assert not STATE.exists()and not BUILD.exists(),'preserve the first actual attempt'
  BUILD.mkdir(parents=True)
  old={r['function']for r in csv.DictReader((PRIOR/'candidates.csv').open())}
  publication=base.unpack(base.CURRENT/'stream-publication.json.gz');candidates=[]
  for n in range(publication['batch']+1):
   for r in map(json.loads,gzip.open(base.CURRENT/'batches'/f'{n:04d}'/'per-function.jsonl.gz','rt')):
    if r.get('compiled')and r.get('verifier_class')=='field_authority'and r['function']not in old:
     candidates.append(dict(id=r['id'],function=r['function'],batch=n,own=r['own_body_verdict']))
  assert candidates
  (BUILD/'failure-candidates.json').write_text(json.dumps(dict(publication=publication,rows=candidates)))
  with zipfile.ZipFile(ARCHIVE)as z:
   for name in ['field-tool','test-local-atomic','control.btf','sources/componentizer/idioms/atomic_memory_footprint.h']:
    target=BUILD/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read('build/'+name))
    if name in ['field-tool','test-local-atomic']:target.chmod(0o755)
  base.prepare()
 elif a.step=='verify':base.verify()
 else:
  s=json.loads(STATE.read_text());m=load('retained_authority_report',PRIOR/'report.py');m.HERE=HERE
  sys.argv=[str(PRIOR/'report.py'),s['raw'],'--runner',str(base.FROZEN/'archive/experiments/wk-whole-kernel'),'--metadata',str(HERE/'host-controls.csv'),'--out',str(HERE)];m.main()
if __name__=='__main__':main()
