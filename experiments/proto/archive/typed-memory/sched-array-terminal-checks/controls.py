#!/usr/bin/env python3
"""Host-only checks of failure policy and retained access properties."""
import argparse,gzip,json,os,subprocess,tarfile,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();raw=a.out.resolve();work=raw/'work/controls';work.mkdir(exist_ok=True)
identity=json.load(gzip.open(raw/'identity.json.gz','rt'));base=Path(identity['baseline']);env=dict(os.environ,EBPFOS_TYPE_BTF=str(Path(identity['frozen']['kernel_build'])/'vmlinux'))
with zipfile.ZipFile(base/'module-sources.zip') as z:source=subprocess.check_output(['llvm-dis-18','-o','-'],input=gzip.decompress(z.read('units/3796.bc.gz'))).decode()
# These are test inputs only. Existing real-image bindings supply the terminal
# descriptor; none of these private test functions is submitted to the kernel.
source+='''
@px2_values = external global [4 x i64]
@px2_pointers = external global [4 x ptr]
@px2_large = external global [65 x i64]
declare void @px2_escape(ptr)
define void @px2_void_store(i64 %i) {
 %p = getelementptr [4 x i64], ptr @px2_values, i64 0, i64 %i
 store volatile i64 9, ptr %p, align 8, !proto_preserve !999999
 ret void
}
define i1 @px2_bool_load(i64 %i) {
 %p = getelementptr [4 x i64], ptr @px2_values, i64 0, i64 %i
 %v = load volatile i64, ptr %p, align 8, !proto_preserve !999999
 %c = icmp ne i64 %v, 0
 ret i1 %c
}
define ptr @px2_pointer_load(i64 %i) {
 %p = getelementptr [4 x ptr], ptr @px2_pointers, i64 0, i64 %i
 %v = load ptr, ptr %p, align 8, !proto_preserve !999999
 ret ptr %v
}
define i64 @px2_integer_skip(i64 %i) {
 %p = getelementptr [4 x i64], ptr @px2_values, i64 0, i64 %i
 %v = load i64, ptr %p
 ret i64 %v
}
define void @px2_constant_skip() {
 %p = getelementptr [4 x i64], ptr @px2_values, i64 0, i64 0
 store i64 9, ptr %p
 ret void
}
define void @px2_stack_skip(i64 %i) {
 %data = alloca [4 x i64]
 %p = getelementptr [4 x i64], ptr %data, i64 0, i64 %i
 store volatile i64 9, ptr %p
 ret void
}
define void @px2_large_skip(i64 %i) {
 %p = getelementptr [65 x i64], ptr @px2_large, i64 0, i64 %i
 store i64 9, ptr %p
 ret void
}
define void @px2_narrow_skip(i6 %i) {
 %p = getelementptr [4 x i64], ptr @px2_values, i64 0, i6 %i
 store i64 9, ptr %p
 ret void
}
define void @px2_escaping_address(i64 %i) {
 %p = getelementptr [4 x i64], ptr @px2_values, i64 0, i64 %i
 call void @px2_escape(ptr %p)
 store volatile i64 9, ptr %p, align 8, !proto_preserve !999999
 ret void
}
!999999 = !{i32 314}
'''
(work/'input.ll').write_text(source)
cmd=['opt-18','-load-pass-plugin='+str(raw/'work/checks.so'),'-passes=proto-terminal-array-checks,verify']
r=subprocess.run([*cmd,work/'input.ll','-S','-o',work/'after.ll'],env=env,capture_output=True);(raw/'controls-first.log.gz').write_bytes(gzip.compress(r.stdout+r.stderr));r.check_returncode();diag=json.loads(r.stdout)
after=(work/'after.ll').read_text();bodies={}
for text in after.split('define ')[1:]:
 signature,body=text.split('{',1);name=signature.split('@',1)[1].split('(',1)[0];bodies[name]=body.split('\n}',1)[0]
counts={}
for row in diag['accesses']:counts[row['function']]=counts.get(row['function'],0)+1
records=[]
for name,expected in [('void_store',1),('bool_load',1),('pointer_load',1),('integer_skip',0),('constant_skip',0),('stack_skip',0),('large_skip',0),('narrow_skip',0),('escaping_address',1)]:
 function='px2_'+name;assert counts.get(function,0)==expected,(function,counts)
 body=bodies[function]
 if expected:
  assert 'switch i64 %i' in body and 'array.out.of.bounds' in body and 'unreachable' in body
  assert body.count('!proto_preserve')==4
  assert 'ret i64 -34' not in body
  if name in ['void_store','bool_load','escaping_address']:assert body.count('volatile i64')==4
  if name=='pointer_load':assert 'phi ptr' in body
  if name=='escaping_address':assert 'call void @px2_escape(ptr %p)' in body and 'getelementptr [4 x i64]' in body
 records.append(dict(case=name,transformed_accesses=expected,constant_copies=4 if expected else 0,scope='host shape only'))
r=subprocess.run([*cmd,work/'after.ll','-S','-o',work/'twice.ll'],env=env,capture_output=True);(raw/'controls-second.log.gz').write_bytes(gzip.compress(r.stdout+r.stderr));r.check_returncode();assert json.loads(r.stdout)['checked_arrays']==0
normalize=lambda s:'\n'.join(l for l in s.splitlines() if not l.startswith('; ModuleID ='))
assert normalize(after)==normalize((work/'twice.ll').read_text());records.append(dict(case='repeat identity',transformed_accesses=0,constant_copies=0,scope='host shape only'))
(raw/'controls.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()))
with tarfile.open(raw/'controls-inputs.tar.gz','w:gz') as t:
 for p in work.iterdir():t.add(p,arcname=p.name)
__import__('shutil').rmtree(work);print(len(records),'host controls pass')
