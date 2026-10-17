#!/usr/bin/env python3
"""Host controls for producer-layout-selected bounds; never admission credit."""
import argparse,gzip,json,os,subprocess,tarfile,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args();raw=a.out.resolve();work=raw/'work/controls';work.mkdir(exist_ok=True)
i=json.load(gzip.open(raw/'identity.json.gz','rt'));image=Path(i['frozen']['kernel_build'])
with zipfile.ZipFile(Path(i['baseline'])/'module-sources.zip') as z:
 source=subprocess.check_output(['llvm-dis-18','-o','-'],input=gzip.decompress(z.read('units/3896.bc.gz'))).decode()
cases=[]
def add(name,expected=1,producer='%base = load ptr, ptr %pp, align 8, !ebpfos.btf.pointee !900001',access='%v = load volatile i64, ptr %address, align 1, !proto_keep !900000\n ret i64 %v',index='%i'):
 global source
 source+='define i64 @px2_'+name+'(ptr %pp, i64 %i, i64 %j) {\n '+producer+'\n %address = getelementptr i64, ptr %base, i64 '+index+'\n '+access+'\n}\n';cases.append((name,expected))
add('load');add('store',access='store volatile i64 %j, ptr %address, align 1, !proto_keep !900000\n ret i64 0')
add('atomic',access='%v = atomicrmw volatile xor ptr %address, i64 %j seq_cst, align 8, !proto_keep !900000\n ret i64 %v')
add('cmpxchg',access='%v = cmpxchg volatile ptr %address, i64 0, i64 %j seq_cst monotonic, align 8, !proto_keep !900000\n %r = extractvalue {i64,i1} %v, 0\n ret i64 %r')
add('returned',producer='%base = call ptr @proto_pointer(ptr %pp), !ebpfos.btf.pointee !900001')
add('null_alternative',producer='%p = load ptr, ptr %pp, align 8\n %c = icmp eq i64 %j, 0\n %base = select i1 %c, ptr %p, ptr null, !ebpfos.btf.pointee !900001')
add('escaped',access='call void @proto_sink(ptr %address)\n %v = load volatile i64, ptr %address, align 1, !proto_keep !900000\n ret i64 %v')
add('two_uses',2,access='%a = load volatile i64, ptr %address, align 1, !proto_keep !900000\n %v = load volatile i64, ptr %address, align 1, !proto_keep !900000\n ret i64 %v')
add('embedded',producer='%base = load ptr, ptr %pp, align 8, !ebpfos.btf.pointee !900002')
add('missing',0,producer='%base = load ptr, ptr %pp, align 8')
for name,node in [('zero_id','900003'),('negative_offset','900004'),('malformed_width','900005'),('larger_object','900006'),('interior_word','900007'),('pointer_field','900008')]:
 add(name,0,producer='%base = load ptr, ptr %pp, align 8, !ebpfos.btf.pointee !'+node)
add('partial',0,access='%x = load i32, ptr %address, align 1\n %v = zext i32 %x to i64\n ret i64 %v')
add('constant',0,index='0')
add('address_only',0,access='%v = ptrtoint ptr %address to i64\n ret i64 %v')
add('stack',0,producer='%stack = alloca i64\n %base = getelementptr i8, ptr %stack, i64 0, !ebpfos.btf.pointee !900001')
source+='declare ptr @proto_pointer(ptr)\ndeclare void @proto_sink(ptr)\n!900000 = !{i32 314}\n!900001 = !{i64 271, i64 0}\n!900002 = !{i64 68271, i64 808}\n!900003 = !{i64 0, i64 0}\n!900004 = !{i64 271, i64 -1}\n!900005 = !{i32 271, i64 0}\n!900006 = !{i64 49995, i64 0}\n!900007 = !{i64 271, i64 1}\n!900008 = !{i64 68271, i64 792}\n'
(work/'input.ll').write_text(source)
env=dict(os.environ,EBPFOS_TYPE_BTF=str(image/'vmlinux'))
cmd=['opt-18','-load-pass-plugin='+str(raw/'work/pointee-word.so'),'-passes=proto-pointee-word-checks,verify']
def run(label,input,output):
 r=subprocess.run([*cmd,input,'-S','-o',output],capture_output=True,env=env);(raw/('controls-'+label+'.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));r.check_returncode();return json.loads(r.stdout)
d=run('first',work/'input.ll',work/'after.ll');s=(work/'after.ll').read_text();bodies={x.split('@',1)[1].split('(',1)[0]:x.split('{',1)[1].split('\n}',1)[0] for x in s.split('define ')[1:]}
counts={}
for r in d['sites']:counts[r['function']]=counts.get(r['function'],0)+1
rows=[]
for name,n in cases:
 body=bodies['px2_'+name];assert counts.get('px2_'+name,0)==n,(name,counts)
 if n:
  assert body.count('icmp ne i64 %i, 0')==n and body.count('ret i64 -34')==n
  assert body.count('!proto_keep')==n
  assert 'nonnull' not in body and 'arg:trusted' not in body
 if name=='atomic':assert 'atomicrmw volatile xor' in body and 'seq_cst, align 8' in body
 if name=='cmpxchg':assert 'cmpxchg volatile' in body and 'seq_cst monotonic, align 8' in body
 if name=='null_alternative':assert 'ptr null' in body
 if name=='escaped':assert body.index('call void @proto_sink')<body.index('icmp ne i64')
 rows.append(dict(case=name,checks=n,scope='host structure only'))
d=run('repeat',work/'after.ll',work/'twice.ll');assert d['checks']==0
normalize=lambda t:'\n'.join(x for x in t.splitlines() if not x.startswith('; ModuleID ='))
assert normalize(s)==normalize((work/'twice.ll').read_text());rows.append(dict(case='repeat identity',checks=0,scope='host structure only'))
(raw/'controls.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
with tarfile.open(raw/'controls-inputs.tar.gz','w:gz') as t:
 for f in work.iterdir():t.add(f,arcname=f.name)
print(len(rows),'host controls pass')
