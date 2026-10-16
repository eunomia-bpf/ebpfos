#!/usr/bin/env python3
"""Host checks for memory-use placement, exact atomic properties and extents."""
import argparse,gzip,json,os,subprocess,tarfile,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();raw=a.out.resolve();work=raw/'work/controls';work.mkdir(exist_ok=True)
i=json.load(gzip.open(raw/'identity.json.gz','rt'));image=Path(i['frozen']['kernel_build'])
with zipfile.ZipFile(Path(i['baseline'])/'module-sources.zip') as z:source=subprocess.check_output(['llvm-dis-18','-o','-'],input=gzip.decompress(z.read('units/4323.bc.gz'))).decode()
source+='%proto_record = type { i64, i64 }\n%proto_word = type { [1 x i64] }\n'
cases=[]
def add(name,body,checks,copies,word=False):
 global source
 source+='define i64 @px2_'+name+'(ptr %object, i64 %i, i64 %j) {\n '+body+'\n}\n';cases.append((name,checks,copies,word))
address='%a = getelementptr [101 x %proto_record], ptr %object, i64 0, i64 %i, i32 1\n '
load='%v = load volatile i64, ptr %a, align 1, !proto_keep !999999\n ret i64 %v'
add('load',address+load,1,101)
add('store',address+'store volatile i64 %j, ptr %a, align 1, !proto_keep !999999\n ret i64 0',1,101)
add('atomic',address+'%v = atomicrmw volatile or ptr %a, i64 %j seq_cst, align 8, !proto_keep !999999\n ret i64 %v',1,101)
add('cmpxchg_unused',address+'%v = cmpxchg volatile ptr %a, i64 0, i64 %j seq_cst monotonic, align 8, !proto_keep !999999\n ret i64 0',1,101)
add('cmpxchg_used',address+'%v = cmpxchg ptr %a, i64 0, i64 %j seq_cst monotonic, align 8\n %x = extractvalue {i64,i1} %v, 0\n ret i64 %x',0,0)
add('two_uses',address+'%v = load volatile i64, ptr %a, align 1, !proto_keep !999999\n '+load.replace('%v =','%w =').replace('ret i64 %v','ret i64 %w'),2,202)
add('escape',address+'call void @proto_sink(ptr %a)\n '+load,1,101)
add('address_only',address+'%v = ptrtoint ptr %a to i64\n ret i64 %v',0,0)
add('unknown_extent','%a = getelementptr %proto_record, ptr %object, i64 %i, i32 1\n '+load,0,0)
add('fixed',address.replace('i64 %i','i64 1')+load,0,0)
add('too_large',address.replace('[101 x','[129 x')+load,0,0)
add('stack','%stack = alloca [101 x %proto_record]\n '+address.replace('ptr %object','ptr %stack')+load,0,0)
add('two_indices','%a = getelementptr [101 x [2 x i64]], ptr %object, i64 0, i64 %i, i64 %j\n '+load,0,0)
prefix='%field = getelementptr [101 x %proto_word], ptr %object, i64 0, i64 %i, i32 0\n %a = getelementptr i64, ptr %field, i64 %j\n '
add('word',prefix+load,1,101,True)
add('word_partial',prefix+'%v = load i32, ptr %a, align 1\n %w = zext i32 %v to i64\n ret i64 %w',0,0)
add('word_array',prefix.replace('%proto_word','[2 x i64]').replace(', i32 0','')+load,0,0)
source+='declare void @proto_sink(ptr)\n!999999 = !{i32 314}\n';(work/'input.ll').write_text(source)
def run(label,inp,out):
 r=subprocess.run(['opt-18','-load-pass-plugin='+str(raw/'work/record-array.so'),'-passes=proto-record-array-checks,verify',inp,'-S','-o',out],env=dict(os.environ,EBPFOS_TYPE_BTF=str(image/'vmlinux')),capture_output=True)
 (raw/('controls-'+label+'.gz')).write_bytes(gzip.compress(r.stdout+r.stderr,mtime=0));r.check_returncode();return json.loads(r.stdout)
d=run('first',work/'input.ll',work/'after.ll');text=(work/'after.ll').read_text();rows=[]
for name,count,copies,word in cases:
 selected=[s for s in d['sites'] if s['function']=='px2_'+name];assert len(selected)==count,(name,d)
 body=text.split('@px2_'+name+'(',1)[1].split('\n}',1)[0]
 if count:
  assert sum(s['cases'] for s in selected)==copies and body.count('!proto_keep')==copies
  assert 'ret i64 -34' in body and 'switch i64 %i' in body
  assert ('record.array.word.outside' in body)==word
  if name=='escape':assert body.index('call void @proto_sink')<body.index('switch i64 %i')
  if name in ['atomic','cmpxchg_unused']:assert body.count('seq_cst')==copies and body.count('volatile')==copies and body.count('align 8')==copies
 rows.append(dict(case=name,checks=count,copies=copies,word_guard=word,scope='host compiler shape; no admission or execution'))
d=run('repeat',work/'after.ll',work/'repeat.ll');assert d['checks']==0
norm=lambda s:'\n'.join(l for l in s.splitlines() if not l.startswith('; ModuleID ='))
assert norm(text)==norm((work/'repeat.ll').read_text());rows.append(dict(case='repeat identity',checks=0,copies=0,word_guard=False,scope='host compiler shape'))
(raw/'controls.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode(),mtime=0))
with tarfile.open(raw/'controls-inputs.tar.gz','w:gz') as t:
 for f in work.iterdir():t.add(f,arcname=f.name)
print(len(rows),'host controls pass')
