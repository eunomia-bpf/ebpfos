#!/usr/bin/env python3
"""Check actual field obligations, instruction operands and guard placement."""
import argparse,gzip,json,re,subprocess,sys,tarfile,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
raw=a.out.resolve();root=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file());work=raw/'work/controls';work.mkdir(exist_ok=True)
sys.path.insert(0,str(root/'experiments/wk-whole-kernel'));import run as wk
identity=json.load(gzip.open(raw/'identity.json.gz','rt'));wk.KERNEL_BUILD=Path(identity['frozen']['kernel_build']);env=wk.environment()
with zipfile.ZipFile(Path(identity['baseline'])/'module-sources.zip') as z:
 source=subprocess.check_output(['llvm-dis-18','-o','-'],input=gzip.decompress(z.read('units/4331.bc.gz'))).decode()
atomic=next(line.strip() for line in source.splitlines() if 'tail call { i32, ptr, i32, i32 } asm sideeffect' in line)
atomic=atomic.replace('%2 =','%result =').replace('ptr %0','ptr %pointer');atomic=re.sub(r', !dbg !\d+','',atomic)
source+='\ndeclare void @px2_sink(ptr)\n'
def stored(name,root_id=68271,offset=792,metadata='!ebpfos.btf.access !999990',value='%value',prefix='',twice=False,volatile=False):
 return f'''define i64 @px2_{name}(ptr "ebpfos.btf.pointee"="{root_id}" %object, ptr %value) {{
 {prefix}
 %destination = getelementptr i8, ptr %object, i64 {offset}
 store {'volatile ' if volatile else ''}ptr {value}, ptr %destination, align 8{', '+metadata if metadata else ''}, !proto_keep !999993
 {'store ptr '+value+', ptr %destination, align 8, '+metadata+', !proto_keep !999993' if twice else ''}
 ret i64 0
}}
'''
source+=stored('required')+stored('missing_description',metadata='')+stored('wrong_offset',offset=800)+stored('wrong_root',root_id=49995)+stored('wrong_type',metadata='!ebpfos.btf.access !999991')+stored('partial_cell',offset=793,metadata='!ebpfos.btf.access !999992')+stored('literal_null',value='null')+stored('escape',prefix='call void @px2_sink(ptr %value)')+stored('two_stores',twice=True)+stored('volatile',volatile=True)
guard='''%null = icmp eq ptr %value, null
 br i1 %null, label %failure, label %normal
failure:
 ret i64 -14
normal:'''
source+=stored('source_guard',prefix=guard)
for name,body,prefix in [('atomic',atomic,''),('atomic_bad_width',atomic.replace('!ebpfos.koperation.memory !15006','!ebpfos.koperation.memory !999994'),''),('atomic_source_guard',atomic,guard.replace('%value','%pointer'))]:
 source+=f'define i64 @px2_{name}(ptr %pointer) {{\n{prefix}\n{body}\nret i64 0\n}}\n'
source+='''!999990 = !{i64 68271, i64 792, i64 270}
!999991 = !{i64 68271, i64 792, i64 271}
!999992 = !{i64 68271, i64 793, i64 270}
!999993 = !{i32 314}
!999994 = !{i32 0, i32 8, i1 true}
'''
(work/'input.ll').write_text(source)
def run(label,input,output):
 result=subprocess.run(['opt-18','-load-pass-plugin='+str(raw/'work/memory-null.so'),'-passes=proto-memory-use-null-checks,verify',input,'-S','-o',output],env=env,capture_output=True)
 (raw/('controls-'+label+'.gz')).write_bytes(gzip.compress(result.stdout+result.stderr,mtime=0));result.check_returncode();return json.loads(result.stdout)
diag=run('first',work/'input.ll',work/'after.ll');after=(work/'after.ll').read_text()
bodies={s.split('@',1)[1].split('(',1)[0]:s.split('{',1)[1].split('\n}',1)[0] for s in after.split('define ' )[1:]}
counts={};conflicts={}
for r in diag['sites']:counts[r['function']]=counts.get(r['function'],0)+1
for r in diag['literal_null_conflicts']:conflicts[r['function']]=conflicts.get(r['function'],0)+1
rows=[]
for name,count in [('required',1),('missing_description',0),('wrong_offset',0),('wrong_root',0),('wrong_type',0),('partial_cell',0),('literal_null',0),('escape',1),('two_stores',1),('volatile',1),('source_guard',0),('atomic',1),('atomic_bad_width',0),('atomic_source_guard',0)]:
 body=bodies['px2_'+name];assert counts.get('px2_'+name,0)==count,(name,counts)
 if count:
  assert body.count('memory.use.null = icmp eq ptr')==1 and 'ret i64 -14' in body
  assert 'arg:trusted' not in body and 'arg:nonnull' not in body
  if name=='escape':assert body.index('call void @px2_sink')<body.index('memory.use.null')
  if name=='two_stores':assert body.count('store ptr %value')==2
  if name=='volatile':assert 'store volatile ptr %value' in body and 'align 8' in body
  if name=='atomic':assert 'asm sideeffect' in body and '={r0},={r1},={r2},={r3},1,2,3' in body and '!ebpfos.koperation.memory' in body
 if name=='literal_null':assert conflicts['px2_literal_null']==1 and 'store ptr null' in body
 rows.append(dict(case=name,checks=count,scope='host compiler shape; no admission or execution'))
diag=run('repeat',work/'after.ll',work/'twice.ll');assert diag['checks']==0
def normalize(s):
 # A fresh LLVMContext can enumerate equal metadata attachments differently.
 # Compare every attachment/value, with only their listing order normalized.
 result=[]
 for line in s.splitlines():
  if line.startswith('; ModuleID ='):continue
  attachments=re.findall(r', ![A-Za-z0-9_.-]+ !\d+',line)
  result.append(re.sub(r', ![A-Za-z0-9_.-]+ !\d+','',line)+''.join(sorted(attachments)))
 return '\n'.join(result)
assert normalize(after)==normalize((work/'twice.ll').read_text())
rows.append(dict(case='repeat identity',checks=0,scope='host compiler shape'))
(raw/'controls.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode(),mtime=0))
with tarfile.open(raw/'controls-inputs.tar.gz','w:gz') as archive:
 for path in work.iterdir():archive.add(path,arcname=path.name)
print(len(rows),'host controls pass',flush=True)
