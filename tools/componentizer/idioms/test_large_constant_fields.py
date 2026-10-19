#!/usr/bin/env python3
"""Proved immutable scalar lookups use compact literals; other reads stay real."""
import argparse,ctypes,json,re,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(__doc__)
 for n in ('before','after','out'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True,text=True);commands.append(dict(label=label,argv=args,rc=q.returncode));(a.out/(label+'.log')).write_text(q.stdout+q.stderr);(a.out/'commands.json').write_text(json.dumps(commands));q.check_returncode();return q.stdout
 values=[(i*65539+17)&0xffffffff for i in range(256)]
 rows=[i*19+7 for i in range(40)]
 ir='''target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
%row = type {ptr,i32,i32}
@target = internal global i64 19
'''
 ir+='@words = internal constant [256 x i32] ['+', '.join('i32 '+str(v)for v in values)+']\n'
 init='['+', '.join('%row {ptr @target,i32 '+str(v)+',i32 99}'for v in rows)+']'
 ir+='@records = internal constant [40 x %row] '+init+'\n'
 ir+='''define i32 @bounded(i32 %n) {
 %small=and i32 %n,255
 %i=zext i32 %small to i64
 %p=getelementptr [256 x i32],ptr @words,i64 0,i64 %i
 %v=load i32,ptr %p
 ret i32 %v
}
define i32 @guarded(i64 %n) {
 %good=icmp ult i64 %n,40
 br i1 %good,label %read,label %exit
read:
 %p=getelementptr [40 x %row],ptr @records,i64 0,i64 %n,i32 1
 %v=load i32,ptr %p
 ret i32 %v
exit:
 ret i32 123
}
define i32 @bit_bounded_field(i32 %n) {
 %small=and i32 %n,31
 %i=zext i32 %small to i64
 %p=getelementptr [40 x %row],ptr @records,i64 0,i64 %i,i32 1
 %v=load i32,ptr %p
 ret i32 %v
}
'''
 for name,storage,op,test,index in [
  ('mutable','internal global','load i32','', '%n'),
  ('weak','weak constant','load i32','', '%n'),
  ('late','internal externally_initialized constant','load i32','', '%n'),
  ('unbounded','internal constant','load i32','', '%n'),
  ('volatile','internal constant','load volatile i32','', '%i'),
  ('atomic','internal constant','load atomic i32','', '%i'),
  ('truncated_guard','internal constant','load i32','%low=trunc i64 %n to i32\n %good=icmp ult i32 %low,40\n br i1 %good,label %read,label %exit\nread:\n', '%n'),
  ('inclusive_guard','internal constant','load i32','%good=icmp ule i64 %n,40\n br i1 %good,label %read,label %exit\nread:\n', '%n'),
 ]:
  ir+='@keep_table_'+name+' = '+storage+' [40 x %row] '+init+'\n'
  bounded='%small=and i64 %n,31\n %i=or i64 %small,0\n'if name in ['mutable','weak','late','volatile','atomic']else''
  if bounded:index='%i'
  suffix=' monotonic,align 4'if name=='atomic'else''
  ir+='define i32 @keep_'+name+'(i64 %n) {\n'+bounded+test+' %p=getelementptr [40 x %row],ptr @keep_'+name+',i64 0,i64 '+index+',i32 1\n %v='+op+',ptr %p'+suffix+'\n ret i32 %v\n'+('exit:\n ret i32 123\n'if test else'')+'}\n'
 ir+='@odd_words = internal constant [256 x i3] ['+', '.join('i3 '+str((i*5+3)&7)for i in range(256))+']\n'
 ir+='define i32 @odd_width(i32 %n) {\n %small=and i32 %n,255\n %i=zext i32 %small to i64\n %p=getelementptr [256 x i3],ptr @odd_words,i64 0,i64 %i\n %v=load i3,ptr %p\n %answer=zext i3 %v to i32\n ret i32 %answer\n}\n'
 (a.out/'input.ll').write_text(ir);run('assemble',['llvm-as-18',a.out/'input.ll','-o',a.out/'input.bc'])
 for arm,plugin in [('before',a.before),('after',a.after)]:
  run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-constant-table-loads,verify','-S',a.out/'input.bc','-o',a.out/(arm+'.ll')])
 before=(a.out/'before.ll').read_text();after=(a.out/'after.ll').read_text();checks=[]
 for n in ['bounded','guarded','bit_bounded_field']:
  body=lambda text:re.search(r'define [^\n]*@'+n+r'\([^\n]*\).*?^}',text,re.M|re.S)[0]
  assert '__ebpfos_integer_constants'not in body(before),n
  assert '__ebpfos_integer_constants'in body(after),n
  assert 'switch 'not in body(after)and 'alloca 'not in body(after),n
  checks.append(dict(case=n,changed=1,source_range_proved=1,extra_runtime_check=0))
 for n in ['mutable','weak','late','unbounded','volatile','atomic','truncated_guard','inclusive_guard']:
  body=lambda text:re.search(r'define [^\n]*@keep_'+n+r'\([^\n]*\).*?^}',text,re.M|re.S)[0]
  normalize=lambda text:re.sub(r'!\d+','!N',text)
  assert normalize(body(before))==normalize(body(after)),n
  checks.append(dict(case=n,changed=0,source_range_proved=int(n in ['mutable','weak','late','volatile','atomic']),extra_runtime_check=0))
 odd=lambda text:re.search(r'define [^\n]*@odd_width\([^\n]*\).*?^}',text,re.M|re.S)[0]
 assert odd(before)==odd(after),'odd scalar widths must keep their original load'
 checks.append(dict(case='odd_scalar_width',changed=0,source_range_proved=1,extra_runtime_check=0))
 assert 'inttoptr'not in after and 'ptrtoint'not in after
 run('again',['opt-18','-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-constant-table-loads,verify','-S',a.out/'after.ll','-o',a.out/'again.ll'])
 assert after.split('\n',1)[1]==(a.out/'again.ll').read_text().split('\n',1)[1]
 libs=[]
 for arm,text in [('before',before),('after',after)]:
  host=text.replace('target triple = "bpf"','target triple = "x86_64-pc-linux-gnu"');(a.out/(arm+'-host.ll')).write_text(host);run(arm+'-host',['clang-18','-O2','-shared','-fPIC',a.out/(arm+'-host.ll'),'-o',a.out/(arm+'.so')]);libs.append(ctypes.CDLL(str((a.out/(arm+'.so')).resolve())))
 pairs=0
 for n,width,inputs in [('bounded',ctypes.c_uint32,list(range(1024))+[0xffffffff]),('guarded',ctypes.c_uint64,list(range(64))+[1<<32,0xffffffffffffffff]),('bit_bounded_field',ctypes.c_uint32,list(range(1024))+[0xffffffff]),('odd_width',ctypes.c_uint32,list(range(256)))]:
  for lib in libs:getattr(lib,n).argtypes=[width];getattr(lib,n).restype=ctypes.c_uint32
  for value in inputs:
   expected=((value*5+3)&7)if n=='odd_width'else values[value&255]if n=='bounded'else rows[value]if n=='guarded'and value<40 else 123 if n=='guarded'else rows[value&31]
   assert [getattr(lib,n)(value)for lib in libs]==[expected,expected],(n,value)
   pairs+=1
 (a.out/'checks.json').write_text(json.dumps(checks));(a.out/'summary.json').write_text(json.dumps(dict(shape_controls=len(checks),host_pairs=pairs,idempotent=True,no_extra_runtime_checks=True)));print(json.dumps(dict(shape_controls=len(checks),host_pairs=pairs)))
if __name__=='__main__':main()
