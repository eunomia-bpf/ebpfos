#!/usr/bin/env python3
"""Subtraction summaries preserve each accumulator's original arithmetic width."""
import argparse,ctypes,gzip,json,random,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(name,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);commands.append(dict(name=name,argv=args,rc=r.returncode));(a.out/(name+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));(a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));r.check_returncode();return r
 def body(name,rb,cb,step=3,mode='valid'):
  declarations=''
  extra=''
  if mode=='store':extra=f'store volatile i{rb} %next,ptr %out,align 1'
  if mode=='call':extra='call void @effect()';declarations='declare void @effect()\n'
  update='%step' if mode=='variable_step' else str(step)
  args=f'i{rb} noundef %n,i{rb} noundef %d,i{cb} noundef %start,ptr %out'
  if mode=='variable_step':args+=f',i{cb} %step'
  progress=',!llvm.loop !0' if mode!='no_progress' else ''
  zero='''%nonzero=icmp ne iRB %d,0
br i1 %nonzero,label %test,label %exit
''' if mode not in ('no_progress','lowered_progress') else 'br label %test\n'
  zero=zero.replace('iRB','i'+str(rb))
  bypass='[ %n,%entry ],' if mode not in ('no_progress','lowered_progress') else ''
  accbypass='[ %start,%entry ],' if mode not in ('no_progress','lowered_progress') else ''
  attributes=' mustprogress willreturn' if mode=='lowered_progress' else ''
  ct='%final' if cb==64 else '%wide'
  extend='' if cb==64 else f'%wide=zext i{cb} %final to i64'
  return f'''define i64 @{name}({args}){attributes} {{
entry:
{zero}test:
%enter=icmp uge i{rb} %n,%d
br i1 %enter,label %loop,label %exit
loop:
%remaining=phi i{rb} [ %n,%test ],[ %next,%loop ]
%counter=phi i{cb} [ %start,%test ],[ %update,%loop ]
%next=sub i{rb} %remaining,%d
%update=add i{cb} %counter,{update}
{extra}
%done=icmp ult i{rb} %next,%d
br i1 %done,label %exit,label %loop{progress}
exit:
%rest=phi i{rb} {bypass}[ %n,%test ],[ %next,%loop ]
%final=phi i{cb} {accbypass}[ %start,%test ],[ %update,%loop ]
store i{rb} %rest,ptr %out,align 1
{extend}
ret i64 {ct}
}}
{declarations}'''
 source='target triple="x86_64-unknown-linux-gnu"\n';valid=[];refused=[]
 for rb in (8,16,32,64):
  for cb in (8,16,32,64):
   for step in (3,-3):
    name=f'width_{rb}_{cb}_{step if step>0 else "neg"}';valid.append((name,rb,cb,step));source+=body(name,rb,cb,step)
 for mode in ('store','call','variable_step'):
  name='refuse_'+mode;refused.append(name);source+=body(name,64,32,mode=mode)
 source+=body('preserve_zero',64,32,mode='no_progress')
 source+=body('preserve_lowered_progress',64,32,mode='lowered_progress')
 source+='!0=distinct !{!0,!1}\n!1=!{!"llvm.loop.mustprogress"}\n'
 (a.out/'source.ll').write_text(source)
 result=run('lower',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=function(ebpfos-subtraction-loops),verify','-S',a.out/'source.ll','-o',a.out/'after.ll'])
 ir=(a.out/'after.ll').read_text()
 for name,*_ in valid:
  fn=ir.split('@'+name+'(',1)[1].split('\n}',1)[0];assert 'subtraction.quotient' in fn,name
 for name in refused:
  fn=ir.split('@'+name+'(',1)[1].split('\n}',1)[0];assert 'subtraction.quotient' not in fn,name
 for name in ('preserve_zero','preserve_lowered_progress'):
  zero=ir.split('@'+name+'(',1)[1].split('\n}',1)[0]
  assert 'subtraction.quotient' in zero and 'subtraction.zero' in zero and 'subtraction.positive' in zero
  assert 'mustprogress' not in zero.split('{',1)[0] and 'willreturn' not in zero.split('{',1)[0]
 # Execute only supported finite functions; refuse fixtures are diagnostics.
 pure='target triple="x86_64-unknown-linux-gnu"\n'+''.join(body(*v) for v in valid)+'!0=distinct !{!0,!1}\n!1=!{!"llvm.loop.mustprogress"}\n'
 (a.out/'pure.ll').write_text(pure)
 run('lower-pure',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=function(ebpfos-subtraction-loops),verify',a.out/'pure.ll','-o',a.out/'after.bc'])
 libs=[]
 for arm,src in [('before',a.out/'pure.ll'),('after',a.out/'after.bc')]:
  run('native-'+arm,['clang-18','-O2','-shared','-fPIC',src,'-o',a.out/(arm+'.so')]);libs.append(ctypes.CDLL(str((a.out/(arm+'.so')).resolve())))
 rng=random.Random(0x535542);records=0;ctype={8:ctypes.c_uint8,16:ctypes.c_uint16,32:ctypes.c_uint32,64:ctypes.c_uint64}
 for name,rb,cb,step in valid:
  fs=[getattr(x,name) for x in libs]
  for f in fs:f.restype=ctypes.c_uint64;f.argtypes=[ctype[rb],ctype[rb],ctype[cb],ctypes.c_void_p]
  limit=(1<<rb)-1;cmask=(1<<cb)-1
  for case in range(128):
   d=0 if case==0 else rng.randrange(1,min(limit,1<<20)+1)
   n=min(limit,(case*7+257)*d)+(0 if not d else rng.randrange(d));n&=limit
   start=rng.getrandbits(cb);outs=[ctype[rb](0) for _ in fs]
   actual=[f(n,d,start,ctypes.byref(o)) for f,o in zip(fs,outs)]
   quotient=n//d if d else 0;expected=(start+quotient*step)&cmask;rest=n%d if d else n
   assert actual==[expected,expected] and [x.value for x in outs]==[rest,rest],(name,n,d,actual,expected)
   records+=1
 summary=dict(lowered=len(valid),refused=len(refused),zero_forms=2,host_records=records,source_effects_retained=True,zero_path_preserved=True,kvm_execution_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
if __name__=='__main__':main()
