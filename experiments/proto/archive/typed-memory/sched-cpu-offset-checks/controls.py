#!/usr/bin/env python3
"""Host checks for exact CPU-offset recipes and preserved source operations."""
import argparse,gzip,json,os,subprocess,tarfile,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();raw=a.out.resolve();work=raw/'work/controls';work.mkdir(exist_ok=True)
identity=json.load(gzip.open(raw/'identity.json.gz','rt'));base=Path(identity['baseline']);image=Path(identity['frozen']['kernel_build'])
with zipfile.ZipFile(base/'module-sources.zip') as z:
 source=subprocess.check_output(['llvm-dis-18','-o','-'],input=gzip.decompress(z.read('units/3733.bc.gz'))).decode()
def recipe(cpu='%cpu',extension='sext',volatile=False,atomic=False,extent=8,first=0,table='__per_cpu_offset',suffix=''):
 prefix='%index'+suffix+' = '+extension+' i32 '+cpu+' to i64\n %slot'+suffix+' = getelementptr ['+str(extent)+' x i64], ptr @'+table+', i64 '+str(first)+', i64 %index'+suffix+'\n '
 prefix+='%value'+suffix+' = load '+('atomic ' if atomic else '')+('volatile ' if volatile else '')+'i64, ptr %slot'+suffix+(' seq_cst' if atomic else '')+', align 8\n '
 return prefix,'%value'+suffix

def function(name,prefix,offset,field=93216,root='__percpu_area'):
 return 'define i64 @px2_'+name+'(i32 %cpu, i32 %other, i1 %condition, i64 %unknown) {\n '+prefix+'%address = add i64 '+offset+', ptrtoint (ptr getelementptr (i8, ptr @'+root+', i64 '+str(field)+') to i64)\n %pointer = inttoptr i64 %address to ptr\n %answer = load volatile i64, ptr %pointer, align 1, !proto_keep !999999\n ret i64 %answer\n}\n'
cases=[]
for name,kw,count in [('direct',{},2),('zero_extend',{'extension':'zext'},2),('volatile_offset',{'volatile':True},0),('atomic_offset',{'atomic':True},0),('wrong_extent',{'extent':4},0),('nonzero_base',{'first':1},0),('unknown_table',{'table':'proto_offset_table'},0)]:
 prefix,offset=recipe(**kw);source+=function(name,prefix,offset);cases.append((name,count))
source+=function('arbitrary_offset','', '%unknown');cases.append(('arbitrary_offset',0))
prefix,offset=recipe();source+=function('outside_area',prefix,offset,field=159040);cases.append(('outside_area',0))
source+=function('unknown_root',prefix,offset,root='proto_cpu_area');cases.append(('unknown_root',0))
for kind in ['phi','select']:
 for same in [True,False]:
  name=kind+('_same' if same else '_different');left,l=recipe(suffix='1');right,r=recipe(cpu='%cpu' if same else '%other',suffix='2')
  if kind=='phi':prefix='br i1 %condition, label %left, label %right\nleft:\n '+left+'br label %join\nright:\n '+right+'br label %join\njoin:\n %chosen = phi i64 [ '+l+', %left ], [ '+r+', %right ]\n '
  else:prefix=left+right+'%chosen = select i1 %condition, i64 '+l+', i64 '+r+'\n '
  source+=function(name,prefix,'%chosen');cases.append((name,2 if same else 0))
source+='@proto_offset_table = external global [8 x i64]\n@proto_cpu_area = external global [159040 x i8]\n!999999 = !{i32 314}\n'
(work/'input.ll').write_text(source)
def run(label,source,target):
 r=subprocess.run(['opt-18','-load-pass-plugin='+str(raw/'work/cpu-offset.so'),'-passes=proto-cpu-offset-checks,verify',source,'-S','-o',target],env=dict(os.environ,EBPFOS_TYPE_BTF=str(image/'vmlinux')),capture_output=True)
 (raw/('controls-'+label+'.gz')).write_bytes(gzip.compress(r.stdout+r.stderr,mtime=0));r.check_returncode();return json.loads(r.stdout)
d=run('first',work/'input.ll',work/'after.ll');text=(work/'after.ll').read_text();rows=[]
for name,n in cases:
 matched=[s for s in d['sites'] if s['function']=='px2_'+name];assert sum(s['guards'] for s in matched)==n,(name,d)
 body=text.split('@px2_'+name+'(',1)[1].split('\n}',1)[0]
 if n:
  assert 'icmp uge i32 %cpu, 8' in body and 'i64 153 to ptr' in body and 'icmp eq ptr %checked.cpu.object, null' in body
  assert 'ret i64 -34' in body and 'ret i64 -14' in body and 'load volatile i64' in body and 'align 1, !proto_keep' in body
  assert 'nonnull' not in body and 'arg:trusted' not in body
 rows.append(dict(case=name,checks=n,scope='host compiler shape; no execution or admission'))
d=run('repeat',work/'after.ll',work/'repeat.ll');assert d['checks']==0
norm=lambda s:'\n'.join(l for l in s.splitlines() if not l.startswith('; ModuleID ='))
assert norm(text)==norm((work/'repeat.ll').read_text());rows.append(dict(case='repeat identity',checks=0,scope='host compiler shape'))
(raw/'controls.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode(),mtime=0))
with tarfile.open(raw/'controls-inputs.tar.gz','w:gz') as t:
 for file in work.iterdir():t.add(file,arcname=file.name)
print(len(rows),'host controls pass')
