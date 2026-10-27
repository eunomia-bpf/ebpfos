#!/usr/bin/env python3
"""Compress derived replay inputs and reproduce the actual guest tables before publication."""
from pathlib import Path
import csv,gzip,hashlib,importlib.util,json,subprocess,zipfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
STATE=ROOT/'.build/wk-whole-kernel/application-evolution-current.json'
def table(name,data):
 with(HERE/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def main():
 s=json.loads(STATE.read_text());w=Path(s['build']);raw=Path(s['raw'])
 spec=importlib.util.spec_from_file_location('app_report',HERE/'report.py');report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report);result=report.report(raw,HERE)
 saved=w/'published-source';saved.mkdir(exist_ok=True)
 sources=list(HERE.glob('*.py'))+list(HERE.glob('*.cpp'))+list(HERE.glob('*.c'))+[ROOT/'tools/componentizer/component_link/guarded_specialize.cpp',ROOT/'tools/componentizer/component_link/test_guarded_specialize.py',ROOT/'experiments/rt-live/component_run.py',*sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c']
 for p in sources:
  target=saved/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
 # The retained actual source explicitly refuses non-syscall task exports.
 with zipfile.ZipFile(ROOT/'results/rt-task-sleeping-20261017-01/inputs.zip')as z:
  p=saved/'task-image-source/task_views.c';p.parent.mkdir(exist_ok=True);p.write_bytes(z.read('source/kernel/ebpfos/task_views.c'))
 members=[p for p in w.rglob('*')if p.is_file()and not p.is_symlink()and not any(x in p.relative_to(w).parts for x in ['guests','readback','__pycache__'])]
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for p in sorted(members):z.write(p,str(p.relative_to(w)))
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
  assert not z.testzip()
  for name in z.namelist():assert z.read(name)==(w/name).read_bytes()
  count=len(z.namelist())
 out=w/'readback';report.report(raw,out);tables=list(out.glob('*.csv'));assert len(tables)==16
 for p in tables:assert p.read_bytes()==(HERE/p.name).read_bytes(),p
 q=subprocess.run(['python3',str(ROOT/'tools/componentizer/component_link/test_guarded_specialize.py')],cwd=ROOT,capture_output=True);assert q.returncode==0,q.stderr
 (raw/'final-host-controls.json.gz').write_bytes(gzip.compress(q.stdout+q.stderr,mtime=0))
 pricing=zipfile.ZipFile(raw/'pricing-controller.zip').read('controller');assert pricing==(w/'controller').read_bytes()
 # Independently recompute the guest's online application/cost decision.
 decisions=list(csv.DictReader((HERE/'decisions.csv').open()));comparisons=list(csv.DictReader((HERE/'comparisons.csv').open()))
 for r in decisions:
  if r['role']!='matched treatment pricing':continue
  data=[a for a in comparisons if a['arm']==r['arm']and a['application']=='memory'];assert len(data)==3
  faster=all(a['passes_five_percent']=='True'for a in data)
  saving=min(max(0,min(int(a[k])for k in ['native_before_ns','native_after_ns','unchanged_ns'])-int(a['revised_ns']))for a in data)
  fits=saving*100>int(r['guest_qualification_ns'])
  assert faster==bool(int(r['faster_all_native_and_original_brackets']))and saving==int(r['minimum_saving_ns'])and fits==bool(int(r['setup_fits']))and(faster and fits)==bool(int(r['keep']))
 table('replay-readback',[dict(check='derived compressed replay members byte equal',actual=count,passed=True,new_KVM_calls=0),dict(check='actual guest tables reproduce byte for byte',actual=len(tables),passed=True,new_KVM_calls=0),dict(check='pricing controller byte equal after conditional instrumentation',actual=1,passed=True,new_KVM_calls=0),dict(check='independent online decision recomputation',actual=2,passed=True,new_KVM_calls=0),dict(check='host compiler controls; 41010 native effect pairs',actual=6,passed=True,new_KVM_calls=0)])
 identities=[]
 for role,p in [('execution-image',Path(s['image'])),('native BTF',Path(s['image']).with_name('vmlinux')),('pricing controller',w/'controller'),('counted controller',w/'controller-counted'),('input observer',w/'observer-inputs.o'),('SQLite library',w/'libsqlite3.so.0')]:identities.append(dict(role=role,path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 for target in ['memory','pipe','exec']:
  for version in [0,1]:
   p=w/target/f'v{version}.o';identities.append(dict(role=target+' version'+str(version),path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 table('identities',identities)
 versions=subprocess.check_output(['clang-18','--version'])+subprocess.check_output(['gcc','--version']);(raw/'compiler-versions.txt.gz').write_bytes(gzip.compress(versions,mtime=0))
 s.update(phase='14 actual guests complete; replay and 16 result tables verified; publication pending',result=result,replay_members=count);STATE.write_text(json.dumps(s));print(json.dumps(dict(**result,replay_members=count)))
if __name__=='__main__':main()
