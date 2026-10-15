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
__attribute__((noinline)) static word salted(unsigned n,word salt,...){
 va_list args;va_start(args,salt);word v=consume(n,args);va_end(args);return v^salt;
}
void family(unsigned kind,word seed,word out[3]){
 word sink=seed^91;
 switch(kind){
 case 0:out[0]=forward(1,seed,&sink);break;
 case 1:out[0]=forward(8,seed,~seed,seed*3,seed*5,seed*7,seed*11,seed*13,seed*17,&sink);break;
 case 2:out[0]=salted(1,seed*19,seed,&sink);break;
 default:out[0]=salted(8,seed*19,seed,~seed,seed*3,seed*5,seed*7,seed*11,seed*13,seed*17,&sink);break;
 }out[1]=sink;out[2]=seed;
}
''')
(w/'driver.c').write_text(r'''
#include <stdio.h>
typedef unsigned long word;
void family(unsigned,word,word *);
int main(void){word state=0x123456789abcdefUL,digest=0;unsigned pairs=0;
 for(unsigned i=0;i<4096;++i)for(unsigned kind=0;kind<4;++kind){
  state^=state<<13;state^=state>>7;state^=state<<17;
  word values[8]={state,~state,state*3,state*5,state*7,state*11,state*13,state*17};
  word sum=0x123456789abcdefUL;unsigned count=(kind&1)?8:1;
  for(unsigned j=0;j<count;++j)sum=(sum^values[j])*17+j;
  word expected=sum^(kind>=2?state*19:0),out[3];family(kind,state,out);
  if(out[0]!=expected||out[1]!=((state^91)^sum)||out[2]!=state)return 7;
  digest=(digest^out[0]^out[1])*31; ++pairs;
 }printf("pairs=%u mismatches=0 digest=%lu\n",pairs,digest);return 0;}
''')
(w/'native.def').write_text('NATIVE_FUNCTION(consume, consume, 0)\n')
run('source',['clang-18','-O1','-g','-fno-semantic-interposition','-emit-llvm','-c',w/'family.c','-o',w/'source.bc'])
run('lower',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-native-varargs,verify',w/'source.bc','-o',w/'packet.bc'],env={k:v for k,v in os.environ.items() if k!='EBPFOS_NATIVE_SET'})
env={**os.environ,'EBPFOS_NATIVE_SET':str((w/'native.def').resolve())}
forward=run('forward',['opt-18','-load-pass-plugin='+str(a.forward_plugin.resolve()),'-passes=ebpfos-native-forward-varargs,verify',w/'packet.bc','-o',w/'forwarded.bc'],env=env)
report=json.loads(forward);assert report['forwarded_calls']==4,report
run('idempotence',['opt-18','-load-pass-plugin='+str(a.forward_plugin.resolve()),'-passes=ebpfos-native-forward-varargs,verify',w/'forwarded.bc','-o',w/'twice.bc'],env=env)
assert (w/'forwarded.bc').read_bytes()==(w/'twice.bc').read_bytes()
(w/'empty.def').write_text('')
empty=run('unregistered',['opt-18','-load-pass-plugin='+str(a.forward_plugin.resolve()),'-passes=ebpfos-native-forward-varargs,verify',w/'packet.bc','-o',w/'unregistered.bc'],env={**env,'EBPFOS_NATIVE_SET':str((w/'empty.def').resolve())})
assert json.loads(empty)['forwarded_calls']==0
before=run('packet-ir',['llvm-dis-18',w/'packet.bc','-o','-']).decode().splitlines()[1:]
after=run('unregistered-ir',['llvm-dis-18',w/'unregistered.bc','-o','-']).decode().splitlines()[1:]
assert before==after
for name,input in [('original',w/'source.bc'),('forwarded',w/'forwarded.bc')]:
    run(name+'-object',['llc-18','-filetype=obj',input,'-o',w/(name+'.o')])
    run(name+'-link',['clang-18','-O2','-static',w/'driver.c',w/(name+'.o'),'-o',w/name])
    run(name+'-host-diagnostic',[w/name])
assert (w/'original-host-diagnostic.log').read_bytes()==(w/'forwarded-host-diagnostic.log').read_bytes()
print('4 forwarding sites; 16384 host diagnostic pairs; unregistered unchanged; idempotent')
