#!/usr/bin/env python3
"""Host shape controls; these do not establish kernel admission/execution."""
import argparse,gzip,json,os,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work/controls';w.mkdir(parents=True,exist_ok=True)
identity=json.loads(gzip.decompress((out/'identity.json.gz').read_bytes()))
env=dict(os.environ,EBPFOS_TYPE_BTF=str(Path(identity['frozen']['kernel_build'])/'vmlinux'))
cases=[('load',4,'i64 %i','load volatile i64, ptr %p',1),
 ('store',4,'i64 %i','store volatile i64 9, ptr %p',1),
 ('constant',4,'i64 0','load i64, ptr %p',0),
 ('too_large',128,'i64 %i','load i64, ptr %p',0),
 ('one_element',1,'i64 %i','load i64, ptr %p',1),
 ('two_indices',4,'i64 %i','load i64, ptr %p',0),
 ('unbounded_pointer',0,'i64 %i','load i64, ptr %p',0)]
records=[]
for name,size,index,operation,expected in cases:
 if name=='unbounded_pointer':source='@data = external global i64\n';address='getelementptr i64, ptr @data, '+index
 elif name=='two_indices':source='@data = external global [4 x [4 x i64]]\n';address='getelementptr [4 x [4 x i64]], ptr @data, i64 0, i64 %i, i64 %i'
 else:source=f'@data = external global [{size} x i64]\n';address=f'getelementptr [{size} x i64], ptr @data, i64 0, '+index
 value='' if name=='store' else '%v = '
 ir='target triple = "bpf"\n'+source+'define i64 @worker(i64 %i) {\n%p = '+address+'\n'+value+operation+'\nret i64 '+('9' if name=='store' else '%v')+'\n}\n'
 (w/(name+'.ll')).write_text(ir)
 args=['opt-18','-load-pass-plugin='+str(out/'work/checks.so'),'-passes=proto-array-checks,verify',str(w/(name+'.ll')),'-S','-o',str(w/(name+'-after.ll'))]
 r=subprocess.run(args,env=env,capture_output=True);assert r.returncode==0,(name,r.stderr.decode())
 data=json.loads(r.stdout);assert data['checked_arrays']==expected,(name,data)
 after=(w/(name+'-after.ll')).read_text()
 if expected:
  assert 'switch i64 %i' in after and 'ret i64 -34' in after
  assert after.count('label %array.in.bounds')>=size
  if name in ['load','store']:assert after.count('volatile i64')==size
 # Exact second-pass identity is a real guard against growing the dispatch.
 second=subprocess.run(['opt-18','-load-pass-plugin='+str(out/'work/checks.so'),'-passes=proto-array-checks,verify',str(w/(name+'-after.ll')),'-S','-o',str(w/(name+'-twice.ll'))],env=env,capture_output=True)
 assert second.returncode==0 and json.loads(second.stdout)['checked_arrays']==0
 normalized=lambda x:'\n'.join(s for s in x.splitlines() if not s.startswith('; ModuleID ='))
 assert normalized(after)==normalized((w/(name+'-twice.ll')).read_text()),name
 records.append(dict(case=name,checked_arrays=expected,constant_cases=data['constant_cases'],idempotent=True))
(out/'controls.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()))
print(len(records),'host controls passed')
