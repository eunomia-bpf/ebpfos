#!/usr/bin/env python3
"""Host controls for layout discovery, access placement and unchanged effects."""
import argparse,gzip,json,subprocess,sys,tarfile,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
raw=a.out.resolve();root=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file());work=raw/'work/controls';work.mkdir(exist_ok=True)
sys.path.insert(0,str(root/'experiments/wk-whole-kernel'));import run as wk
identity=json.load(gzip.open(raw/'identity.json.gz','rt'));wk.KERNEL_BUILD=Path(identity['frozen']['kernel_build'])
env=dict(wk.environment(),EBPFOS_NATIVE_SET=str(raw/'work/native.def'))
with zipfile.ZipFile(Path(identity['baseline'])/'module-sources.zip') as z:
 source=subprocess.check_output(['llvm-dis-18','-o','-'],input=gzip.decompress(z.read('units/4066.bc.gz'))).decode()
def function(name,root_id=68271,address='%object',prefix='',access=None,ret=None,index='%i',index_type='i64'):
 attr=(' "ebpfos.btf.pointee"="'+str(root_id)+'"') if root_id else ''
 return f'''define i64 @px2_{name}(ptr{attr} %object, ptr %unknown, {index_type} %i, i1 %condition) {{
 {prefix}
 %word = getelementptr i64, ptr {address}, {index_type} {index}
 {access or '%value = load volatile i64, ptr %word, align 1, !proto_keep !999999'}
 {ret or 'ret i64 %value'}
}}
'''
source+=function('argument_field')
source+=function('unknown',root_id=None)
source+=function('invalid_type',root_id=999999)
source+=function('pointer_field',root_id=67761)
source+=function('loaded_field',root_id=67761,address='%loaded',prefix='%loaded = load ptr, ptr %object, align 8')
source+=function('complete_word',root_id=49982)
source+=function('larger_array',root_id=49995)
source+=function('mixed',address='%mixed',prefix='%mixed = select i1 %condition, ptr %object, ptr %unknown')
source+=function('nullable',address='%nullable',prefix='%nullable = select i1 %condition, ptr %object, ptr null')
source+=function('escape',access='call void @px2_sink(ptr %word)\n %value = load volatile i64, ptr %word, align 1, !proto_keep !999999')
source+=function('two_uses',access='%first = load volatile i64, ptr %word, align 1, !proto_keep !999999\n %value = load volatile i64, ptr %word, align 1, !proto_keep !999999')
source+=function('store',access='store volatile i64 %i, ptr %word, align 1, !proto_keep !999999',ret='ret i64 0')
source+=function('atomic',access='%value = atomicrmw volatile or ptr %word, i64 %i seq_cst, align 8, !proto_keep !999999')
source+=function('cmpxchg',access='%pair = cmpxchg volatile ptr %word, i64 0, i64 %i seq_cst monotonic, align 8, !proto_keep !999999\n %value = extractvalue {i64,i1} %pair, 0')
source+=function('partial',access='%part = load i32, ptr %word, align 1\n %value = zext i32 %part to i64')
source+=function('fixed',index='0')
source+=function('narrow',index_type='i32')
source+=function('unused_address',access='',ret='ret i64 0').replace('%value = load volatile i64, ptr %word, align 1, !proto_keep !999999','')
source+=function('source_structure',root_id=None,address='%field',prefix='%field = getelementptr %struct.task_struct, ptr %unknown, i64 0, i32 31')
source+=function('source_pointer_field',root_id=None,address='%field',prefix='%field = getelementptr %struct.task_struct, ptr %unknown, i64 0, i32 23')
source+=function('source_structure_partial',root_id=None,address='%field',prefix='%field = getelementptr %struct.task_struct, ptr %unknown, i64 0, i32 31',access='%part = load i32, ptr %word, align 1\n %value = zext i32 %part to i64')
source+='declare void @px2_sink(ptr)\n!999999 = !{i32 314}\n'
(work/'input.ll').write_text(source)
def run(label,input,output):
 command=['opt-18','-load-pass-plugin='+str(raw/'work/structure-word.so'),'-passes=proto-structure-word-checks,verify',input,'-S','-o',output]
 result=subprocess.run(command,env=env,capture_output=True)
 (raw/('controls-'+label+'.gz')).write_bytes(gzip.compress(result.stdout+result.stderr,mtime=0));result.check_returncode();return json.loads(result.stdout)
diag=run('first',work/'input.ll',work/'after.ll');after=(work/'after.ll').read_text()
bodies={t.split('@',1)[1].split('(',1)[0]:t.split('{',1)[1].split('\n}',1)[0] for t in after.split('define ')[1:]}
counts={}
for row in diag['sites']:counts[row['function']]=counts.get(row['function'],0)+1
rows=[]
for name,count in [('argument_field',1),('unknown',0),('invalid_type',0),('pointer_field',0),('loaded_field',1),('complete_word',0),('larger_array',0),('mixed',0),('nullable',1),('escape',1),('two_uses',2),('store',1),('atomic',1),('cmpxchg',1),('partial',0),('fixed',0),('narrow',0),('unused_address',0),('source_structure',1),('source_pointer_field',0),('source_structure_partial',0)]:
 body=bodies['px2_'+name];assert counts.get('px2_'+name,0)==count,(name,counts)
 if count:
  assert body.count('icmp ne i64 %i, 0')==count and body.count('!proto_keep')==count
  assert 'ret i64 -34' in body and 'nonnull' not in body
  if name=='escape':assert body.index('call void @px2_sink')<body.index('record.word.outside')
  if name=='nullable':assert 'ptr null' in body
  if name in ['atomic','cmpxchg']:assert 'volatile' in body and 'seq_cst' in body and 'align 8' in body
 rows.append(dict(case=name,checks=count,scope='host compiler shape; no admission or execution'))
diag=run('repeat',work/'after.ll',work/'twice.ll');assert diag['checks']==0
normalize=lambda s:'\n'.join(l for l in s.splitlines() if not l.startswith('; ModuleID ='))
assert normalize(after)==normalize((work/'twice.ll').read_text())
rows.append(dict(case='repeat identity',checks=0,scope='host compiler shape'))
bad='target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n%struct.task_struct = type { [2 x i64] }\n'+function('wrong_source_layout',root_id=None,address='%field',prefix='%field = getelementptr %struct.task_struct, ptr %unknown, i64 0, i32 0')+'!999999 = !{i32 314}\n'
(work/'bad.ll').write_text(bad);diag=run('bad-layout',work/'bad.ll',work/'bad-after.ll');assert diag['checks']==0
rows.append(dict(case='wrong complete source layout',checks=0,scope='host compiler shape'))
(raw/'controls.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode(),mtime=0))
with tarfile.open(raw/'controls-inputs.tar.gz','w:gz') as archive:
 for file in work.iterdir():archive.add(file,arcname=file.name)
print(len(rows),'host controls pass',flush=True)
