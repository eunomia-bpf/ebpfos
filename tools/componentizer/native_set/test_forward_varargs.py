#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One SysV forwarding family, including GP overflow and pointer side effects."""
import argparse,json,os,subprocess
from pathlib import Path
p=argparse.ArgumentParser(__doc__)
p.add_argument('--plugin',type=Path,required=True);p.add_argument('--forward-plugin',type=Path,required=True)
p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.out;w.mkdir(parents=True,exist_ok=True)
commands=[]
def run(name,argv,**kw):
    argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,**kw)
    (w/(name+'.log')).write_bytes(r.stdout+r.stderr)
    commands.append(dict(name=name,argv=argv,rc=r.returncode));(w/'commands.json').write_text(json.dumps(commands,indent=2))
    r.check_returncode();return r.stdout
(w/'family.c').write_text(r'''
#include <stdarg.h>
typedef unsigned long word;
__attribute__((noinline)) word consume(unsigned n,va_list args){
 word sum=0x123456789abcdefUL;
 for(unsigned i=0;i<n;++i)sum=(sum^va_arg(args,word))*17+i;
 word *sink=va_arg(args,word *);*sink^=sum;return sum;
}
__attribute__((noinline)) static word forward(unsigned n,...){
 va_list args;va_start(args,n);word v=consume(n,args);va_end(args);return v;
}
__attribute__((noinline)) word adjust(word value,word salt){return (value+salt)^(salt<<7);}
__attribute__((noinline)) static word multi(unsigned n,word salt,...){
 va_list args,copy;va_start(args,salt);va_copy(copy,args);word v=consume(n,args);
 if(salt&1)v^=consume(n,copy)+salt;else v+=salt;
 va_end(copy);va_end(args);return adjust(v,salt);
}
__attribute__((noinline)) static word nested(unsigned n,word salt,...){
 va_list args;va_start(args,salt);word v=consume(n,args);va_end(args);
 word local=salt^0xa5;word next=forward(1,v,&local);return next+local+salt;
}
__attribute__((noinline)) word salted(unsigned n,word *a,word *b,word *c,word *tag,word salt,...){
 va_list args;va_start(args,salt);word v=consume(n,args);va_end(args);return v^salt^*a^*b^*c^*tag;
}
void family(unsigned kind,word seed,word out[3]){
 word sink=seed^91,a=seed*23,b=seed*29,c=seed*31,tag=(unsigned)(seed*37);
 switch(kind){
 case 0:out[0]=forward(1,seed,&sink);break;
 case 1:out[0]=forward(8,seed,~seed,seed*3,seed*5,seed*7,seed*11,seed*13,seed*17,&sink);break;
 case 2:out[0]=salted(1,&a,&b,&c,&tag,seed*19,seed,&sink);break;
 case 3:out[0]=salted(8,&a,&b,&c,&tag,seed*19,seed,~seed,seed*3,seed*5,seed*7,seed*11,seed*13,seed*17,&sink);break;
 case 4:out[0]=multi(1,seed*19,seed,&sink);break;
 case 5:out[0]=multi(8,seed*19,seed,~seed,seed*3,seed*5,seed*7,seed*11,seed*13,seed*17,&sink);break;
 case 6:out[0]=nested(1,seed*19,seed,&sink);break;
 default:out[0]=nested(8,seed*19,seed,~seed,seed*3,seed*5,seed*7,seed*11,seed*13,seed*17,&sink);break;
 }out[1]=sink;out[2]=seed;
}
''')
(w/'driver.c').write_text(r'''
#include <stdio.h>
typedef unsigned long word;
void family(unsigned,word,word *);
int main(void){word state=0x123456789abcdefUL,digest=0;unsigned pairs=0;
 for(unsigned i=0;i<4096;++i)for(unsigned kind=0;kind<8;++kind){
  state^=state<<13;state^=state>>7;state^=state<<17;
  word values[8]={state,~state,state*3,state*5,state*7,state*11,state*13,state*17};
  word sum=0x123456789abcdefUL;unsigned count=(kind&1)?8:1;
  for(unsigned j=0;j<count;++j)sum=(sum^values[j])*17+j;
  word salt=state*19,expected=sum^((kind==2||kind==3)?salt^(state*23)^(state*29)^(state*31)^(unsigned)(state*37):0),sink=(state^91)^sum,out[3];
  if(kind==4||kind==5){word v=sum;if(salt&1){v^=sum+salt;sink=state^91;}else v+=salt;expected=(v+salt)^(salt<<7);}
  if(kind>=6){word next=(0x123456789abcdefUL^sum)*17;expected=next+((salt^0xa5)^next)+salt;}
  family(kind,state,out);
  if(out[0]!=expected||out[1]!=sink||out[2]!=state)return 7;
  digest=(digest^out[0]^out[1])*31; ++pairs;
 }printf("pairs=%u mismatches=0 digest=%lu\n",pairs,digest);return 0;}
''')
(w/'native.def').write_text('NATIVE_FUNCTION(consume, consume, 0)\n')
run('source',['clang-18','-O1','-g','-fno-semantic-interposition','-emit-llvm','-c',w/'family.c','-o',w/'source.bc'])
run('lower',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-native-varargs,verify',w/'source.bc','-o',w/'packet.bc'],env={k:v for k,v in os.environ.items() if k!='EBPFOS_NATIVE_SET'})
env={**os.environ,'EBPFOS_NATIVE_SET':str((w/'native.def').resolve())}
forward=run('forward',['opt-18','-load-pass-plugin='+str(a.forward_plugin.resolve()),'-passes=ebpfos-native-forward-varargs,verify',w/'packet.bc','-o',w/'forwarded.bc'],env=env)
packet=run('lowered-ir',['llvm-dis-18',w/'packet.bc','-o','-']).decode()
assert 'sysv-x86_64-gp6-overflow8;0:i32;5:i64' in packet
report=json.loads(forward);assert report['forwarded_calls']==9,report
run('idempotence',['opt-18','-load-pass-plugin='+str(a.forward_plugin.resolve()),'-passes=ebpfos-native-forward-varargs,verify',w/'forwarded.bc','-o',w/'twice.bc'],env=env)
assert json.loads((w/'idempotence.log').read_text())['forwarded_calls']==0
first=run('first-ir',['llvm-dis-18',w/'forwarded.bc','-o','-']).decode().splitlines()[1:]
second=run('twice-ir',['llvm-dis-18',w/'twice.bc','-o','-']).decode().splitlines()[1:]
assert first==second
(w/'empty.def').write_text('')
empty=run('unregistered',['opt-18','-load-pass-plugin='+str(a.forward_plugin.resolve()),'-passes=ebpfos-native-forward-varargs,verify',w/'packet.bc','-o',w/'unregistered.bc'],env={**env,'EBPFOS_NATIVE_SET':str((w/'empty.def').resolve())})
# Source inlining grants no native binding. Unknown ordinary consumers remain
# present and must still pass the normal importer/linker, independently.
assert json.loads(empty)['forwarded_calls']==9
before=run('packet-ir',['llvm-dis-18',w/'packet.bc','-o','-']).decode()
after=run('unregistered-ir',['llvm-dis-18',w/'unregistered.bc','-o','-']).decode()
assert 'call i64 @consume' in after and 'call i64 @adjust' in after
assert '.ksyms' not in after and 'ebpfos.native.entry' not in after
# Ordinary functions without a prepared ABI witness remain byte-for-byte IR.
run('unprepared',['opt-18','-load-pass-plugin='+str(a.forward_plugin.resolve()),'-passes=ebpfos-native-forward-varargs,verify',w/'source.bc','-o',w/'unprepared.bc'],env=env)
original=run('source-ir',['llvm-dis-18',w/'source.bc','-o','-']).decode().splitlines()[1:]
unchanged=run('unprepared-ir',['llvm-dis-18',w/'unprepared.bc','-o','-']).decode().splitlines()[1:]
assert original==unchanged
for name,input in [('original',w/'source.bc'),('forwarded',w/'forwarded.bc')]:
    run(name+'-object',['llc-18','-filetype=obj',input,'-o',w/(name+'.o')])
    run(name+'-link',['clang-18','-O2','-static',w/'driver.c',w/(name+'.o'),'-o',w/name])
    run(name+'-host-diagnostic',[w/name])
assert (w/'original-host-diagnostic.log').read_bytes()==(w/'forwarded-host-diagnostic.log').read_bytes()
print('9 forwarding sites; 32768 host diagnostic pairs; missing bindings preserved; unprepared unchanged; idempotent')
# Optimized Linux wrappers can be fastcc. Match the actual call convention;
# inlining preserves it without guessing a native C call ABI. Recursive or
# interposable bodies retain their original unresolved call boundaries.
(w/'boundaries.ll').write_text(r'''
target triple = "x86_64-pc-linux-gnu"
declare i64 @consume(i32,ptr)
define internal fastcc i64 @fast(ptr %p) #0 {
 %v=call i64 @consume(i32 1,ptr %p)
 ret i64 %v
}
define internal i64 @self(ptr %p) #0 {
 %v=call i64 @self(ptr %p)
 ret i64 %v
}
define internal i64 @left(ptr %p) #0 {
 %a=call i64 @right(ptr %p)
 %b=call i64 @cross(ptr %p)
 %v=add i64 %a,%b
 ret i64 %v
}
define internal i64 @right(ptr %p) #0 {
 %v=call i64 @left(ptr %p)
 ret i64 %v
}
define internal i64 @cross(ptr %p) #0 {
 %v=call i64 @right(ptr %p)
 ret i64 %v
}
define weak i64 @interposed(ptr %p) #0 {
 %v=call i64 @consume(i32 1,ptr %p)
 ret i64 %v
}
define i64 @root(ptr %p) {
 %a=call fastcc i64 @fast(ptr %p)
 %b=call i64 @self(ptr %p)
 %c=call i64 @left(ptr %p)
 %d=call i64 @interposed(ptr %p)
 %v=add i64 %a,%b
 %x=add i64 %c,%d
 %y=add i64 %v,%x
 ret i64 %y
}
attributes #0={"ebpfos.varargs"="sysv-x86_64-gp6-overflow8"}
''')
controls=json.loads(run('boundaries',['opt-18','-load-pass-plugin='+str(a.forward_plugin.resolve()),'-passes=ebpfos-native-forward-varargs,verify',w/'boundaries.ll','-S','-o',w/'boundaries-after.ll'],env=env))
assert controls['forwarded_calls']==1,controls
assert sum(x.get('reason')=='recursive prepared variadic body' for x in controls['wrappers'])==4
result=(w/'boundaries-after.ll').read_text()
assert 'call fastcc i64 @fast' not in result
assert 'call i64 @self' in result and 'call i64 @left' in result and 'call i64 @interposed' in result
print('fastcc forwarded; self/mutual recursion and interposition preserved')
