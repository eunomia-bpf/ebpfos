#!/usr/bin/env python3
"""Host shape controls, using existing image layouts without pointer promises."""
import argparse,gzip,json,subprocess,tarfile,shutil,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
raw=a.out.resolve();root=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file());work=raw/'work/controls';work.mkdir(exist_ok=True)
sys.path.insert(0,str(root/'experiments/wk-whole-kernel'));import run as wk
identity=json.load(gzip.open(raw/'identity.json.gz','rt'));wk.KERNEL_BUILD=Path(identity['frozen']['kernel_build'])
env=dict(wk.environment(),EBPFOS_NATIVE_SET=str(raw/'work/native.def'))
source=subprocess.check_output(['llvm-dis-18','-o','-'],input=gzip.decompress((raw/'before-units/4235.bc.gz').read_bytes())).decode()
def function(name,result='i64',address='%base',prefix='',access=None,ret=None):
 return f'''define {result} @px2_{name}(ptr %unknown, i64 %i, i1 %condition) {{
 %cell = getelementptr [4 x ptr], ptr @housekeeping, i64 0, i64 0
 %loaded = load volatile ptr, ptr %cell, align 8
 %base = select i1 %condition, ptr @__cpu_possible_mask, ptr %loaded
 {prefix}
 %word = getelementptr i64, ptr {address}, i64 %i
 {access or ' %value = load volatile i64, ptr %word, align 1, !proto_keep !999999'}
 {ret or ('ret i64 %value' if result=='i64' else 'ret void')}
}}
'''
source+=function('loaded_word')
source+=function('unknown',address='%unknown')
source+=function('mixed',address='%mixed',prefix='%mixed = select i1 %condition, ptr %base, ptr %unknown')
source+=function('null_alternative',address='%nullable',prefix='%nullable = select i1 %condition, ptr %base, ptr null')
source+=function('escape',access='call void @px2_sink(ptr %word)\n %value = load volatile i64, ptr %word, align 1, !proto_keep !999999')
source+=function('two_uses',access='%first = load volatile i64, ptr %word, align 1, !proto_keep !999999\n %value = load volatile i64, ptr %word, align 1, !proto_keep !999999')
source+=function('store',result='void',access='store volatile i64 %i, ptr %word, align 1, !proto_keep !999999')
source+=function('atomic',access='%value = load atomic i64, ptr %word monotonic, align 8')
source+=function('partial',access='%v = load i32, ptr %word, align 1\n %value = zext i32 %v to i64')
source+=function('direct_global',address='@__cpu_possible_mask')
source+=function('larger_object',address='@housekeeping')
source+=function('fixed_index').replace('@px2_fixed_index','@px2_fixed_index').replace('ptr %base, i64 %i','ptr %base, i64 0')
source+='declare void @px2_sink(ptr)\n!999999 = !{i32 314}\n'
(work/'input.ll').write_text(source)
cmd=['opt-18','-load-pass-plugin='+str(raw/'work/checks.so'),'-passes=proto-loaded-word-checks,verify']
def run(label,input,output):
 r=subprocess.run([*cmd,input,'-S','-o',output],env=env,capture_output=True)
 (raw/('controls-'+label+'.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));r.check_returncode();return json.loads(r.stdout)
diag=run('first',work/'input.ll',work/'after.ll');after=(work/'after.ll').read_text()
bodies={t.split('@',1)[1].split('(',1)[0]:t.split('{',1)[1].split('\n}',1)[0] for t in after.split('define ')[1:]}
counts={}
for row in diag['sites']:counts[row['function']]=counts.get(row['function'],0)+1
rows=[]
for name,expected in [('loaded_word',1),('unknown',0),('mixed',0),('null_alternative',1),('escape',1),('two_uses',2),('store',1),('atomic',0),('partial',0),('direct_global',0),('larger_object',0),('fixed_index',0)]:
 body=bodies['px2_'+name];assert counts.get('px2_'+name,0)==expected,(name,counts)
 if expected:
  assert body.count('icmp ne i64 %i, 0')==expected
  assert body.count('!proto_keep')==expected
  assert '"ebpfos.btf.pointee"' not in body and 'nonnull' not in body
  if name=='store':assert 'unreachable' in body and 'store volatile i64 %i' in body
  else:assert 'ret i64 -34' in body
  if name=='escape':assert 'call void @px2_sink(ptr %word)' in body
  if name=='null_alternative':assert 'ptr null' in body
 rows.append(dict(case=name,checks=expected,scope='host shape only; no admission or execution'))
diag=run('repeat',work/'after.ll',work/'twice.ll');assert diag['word_checks']==0
normalize=lambda s:'\n'.join(l for l in s.splitlines() if not l.startswith('; ModuleID ='))
assert normalize(after)==normalize((work/'twice.ll').read_text())
rows.append(dict(case='repeat identity',checks=0,scope='host shape only'))
(raw/'controls.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
with tarfile.open(raw/'controls-inputs.tar.gz','w:gz') as archive:
 for file in work.iterdir():archive.add(file,arcname=file.name)
shutil.rmtree(work);print(len(rows),'host controls pass',flush=True)
