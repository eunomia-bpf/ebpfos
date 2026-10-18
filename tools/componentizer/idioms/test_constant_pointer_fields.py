#!/usr/bin/env python3
"""Immutable record fields keep initialized data addresses and NULL entries."""
import argparse,ctypes,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True,text=True)
  (a.out/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(argv=args,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));q.check_returncode();return q.stdout
 prefix='''target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
%pair = type {ptr, i64}
%odd = type {i8, ptr, i16}
@a = internal global [2 x i64] [i64 11,i64 17]
@b = internal global i64 29
@alias = internal alias i64,ptr @b
@rows = internal constant [4 x %pair] [%pair {ptr @a,i64 5},%pair {ptr null,i64 6},%pair {ptr @alias,i64 7},%pair {ptr getelementptr ([2 x i64],ptr @a,i64 0,i64 1),i64 8}]
@odd = internal constant [4 x %odd] [%odd {i8 1,ptr @a,i16 2},%odd {i8 3,ptr null,i16 4},%odd {i8 5,ptr @alias,i16 6},%odd {i8 7,ptr getelementptr ([2 x i64],ptr @a,i64 0,i64 1),i16 8}]
@mutable = internal global [4 x %pair] zeroinitializer
@weak = weak constant [4 x %pair] zeroinitializer
@late = internal externally_initialized constant [4 x %pair] zeroinitializer
@external = external constant [4 x %pair]
@tls = internal thread_local constant [4 x %pair] zeroinitializer
@integer = internal constant [2 x %pair] [%pair {ptr inttoptr(i64 7 to ptr),i64 1},%pair {ptr @a,i64 2}]
@poison = internal constant [2 x %pair] [%pair {ptr poison,i64 1},%pair {ptr @a,i64 2}]
@undef = internal constant [2 x %pair] [%pair {ptr undef,i64 1},%pair {ptr @a,i64 2}]
@code = internal constant [2 x %pair] [%pair {ptr @read_prefix,i64 1},%pair {ptr @a,i64 2}]
'''
 cases={}
 def add(n,t='[4 x %pair]',g='rows',suffix=',i32 0',index='i64 %i',op='load ptr',cast='',args='i64 %i',extra=''):
  body=cast+f'%p = getelementptr {t},ptr @{g},i64 0,{index}{suffix}\n%v = {op},ptr %p{extra}\nret ptr %v\n';cases[n]=(args,body)
 add('field');add('prefix',suffix='');add('odd','[4 x %odd]','odd',',i32 1','i64 %index',cast='%index = zext i32 %i to i64\n',args='i32 %i')
 add('wide_odd','[4 x %odd]','odd',',i32 1')
 for n in ['mutable','weak','late','external','tls']:add(n,g=n)
 for n in ['integer','poison','undef','code']:add(n,t='[2 x %pair]',g=n)
 add('volatile',op='load volatile ptr');add('atomic',op='load atomic ptr',extra=' seq_cst,align 8')
 add('wrong_view',t='[5 x %pair]');add('variable_field',t='[4 x [2 x ptr]]',suffix=',i64 %j',args='i64 %i,i64 %j')
 source=prefix+'\n'.join('define ptr @read_'+n+'('+args+') {\n'+body+'}\n'for n,(args,body)in cases.items())
 (a.out/'source.ll').write_text(source);base=['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-constant-table-loads,verify']
 stats=json.loads(run('lower',[*base,'-S',a.out/'source.ll','-o',a.out/'after.ll']))
 after=(a.out/'after.ll').read_text();accepted={'field','prefix','odd'}
 for n in cases:
  body=after.split('@read_'+n+'(',1)[1].split('\n}',1)[0]
  assert ('load ' not in body)==(n in accepted),(n,body)
 assert stats==dict(pointer_table_loads=3,integer_table_loads=0,finite_global_reads=0, constant_byte_copies=0,functions=3),stats
 assert not any(json.loads(run('repeat',[*base,'-S',a.out/'after.ll','-o',a.out/'twice.ll'])).values())
 normalize=lambda s:'\n'.join(s.splitlines()[1:])
 assert normalize(after)==normalize((a.out/'twice.ll').read_text())
 (a.out/'native.ll').write_text(source.replace('target triple = "bpf"','target triple = "x86_64-pc-linux-gnu"'))
 run('native-format',['opt-18','-passes=verify','-S',a.out/'native.ll','-o',a.out/'native-before.ll'])
 run('native-pass',[*base,'-S',a.out/'native.ll','-o',a.out/'native-after.ll'])
 assert normalize((a.out/'native-before.ll').read_text())==normalize((a.out/'native-after.ll').read_text())
 libraries=[]
 for label,s in [('source',source),('lowered',after)]:
  # Unused excluded declarations are resolved only for this host identity check.
  s=s.replace('target triple = "bpf"','target triple = "x86_64-pc-linux-gnu"').replace('@external = external constant [4 x %pair]','@external = internal constant [4 x %pair] zeroinitializer')
  # Keep targets externally visible to compare identity within each library.
  s=s.replace('@a = internal global','@a = global').replace('@b = internal global','@b = global')
  (a.out/(label+'.native.ll')).write_text(s);run(label+'-library',['clang-18','-O2','-shared','-fPIC',a.out/(label+'.native.ll'),'-o',a.out/(label+'.so')]);libraries.append(ctypes.CDLL(str((a.out/(label+'.so')).resolve())))
 pairs=0
 for n in accepted:
  for lib in libraries:
   fn=getattr(lib,"read_"+n);fn.argtypes=[ctypes.c_uint32 if n=='odd'else ctypes.c_uint64];fn.restype=ctypes.c_void_p
  for wrap in ([0]if n=='odd'else[0,1<<60,1<<61,-(1<<60)]):
   for i in range(4):
    for lib in libraries:
     av=ctypes.addressof((ctypes.c_uint64*2).in_dll(lib,'a'));bv=ctypes.addressof(ctypes.c_uint64.in_dll(lib,'b'));expected=[av,None,bv,av+8][i]
     assert getattr(lib,"read_"+n)(wrap+i)==expected,(n,wrap,i)
    pairs+=1
 summary=dict(projected_fields=len(accepted),exclusions=len(cases)-len(accepted),host_pairs=pairs,NULL_preserved=True,idempotent=True,native_unchanged=True)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
if __name__=='__main__':main()
