#!/usr/bin/env python3
"""Wider loop interfaces, protected size relations and host diagnostics."""
import argparse,re,subprocess
from pathlib import Path
SOURCE=r'''
typedef unsigned long long word;
volatile word effects;
__attribute__((noinline)) word wide(word a,word b,word c,word d,word e,word f){
 word sum=a;for(unsigned i=0;i<10000;++i){sum=sum*33+b+(c^i)+d+e+f;++effects;}return sum;
}
__attribute__((noinline)) word wide_pointer(const word *p,word a,word b,word c,word d,word e){
 if(!p)return 7;word sum=a;
 for(unsigned i=0;i<10000;++i){sum=sum*33+*p+b+(c^i)+d+e;++effects;}return sum;
}
__attribute__((noinline)) word size_register(const word *p,word n,word a,word b,word c,word d){
 if(!p || n<8)return 9;word sum=a;
 for(unsigned i=0;i<10000;++i){sum=sum*33+*p+n+b+(c^i)+d;++effects;}return sum;
}
__attribute__((noinline)) word size_packet(const word *p,word a,word b,word c,word n){
 if(!p || n<8)return 11;word sum=a;
 for(unsigned i=0;i<10000;++i){sum=sum*33+*p+n+b+(c^i);++effects;}return sum;
}
__attribute__((noinline)) word pointers(const word *p,const word *q,const word *r,const word *s,word a){
 if(!p || !q || !r || !s)return 13;word sum=a;
 for(unsigned i=0;i<10000;++i){sum=sum*33+*p+*q+*r+*s+i;++effects;}return sum;
}
'''
CONTROL=r'''
#include <stdint.h>
#include <stdio.h>
extern volatile uint64_t effects;
extern uint64_t wide(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
extern uint64_t original_wide(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
extern uint64_t wide_pointer(const uint64_t*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
extern uint64_t original_wide_pointer(const uint64_t*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
extern uint64_t size_register(const uint64_t*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
extern uint64_t original_size_register(const uint64_t*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
uint64_t host_bpf_loop(unsigned n,uint64_t (*cb)(unsigned,void*),void *ctx,uint64_t flags){
 if(flags || n>8388608)return -7;
 for(unsigned i=0;i<n;++i)if(cb(i,ctx))return i+1;return n;
}
int main(void){
 unsigned cases=0;
 for(unsigned i=0;i<128;++i){
  uint64_t a=i<64?i:~0ULL-i,b=a^0x123456789abcdef0ULL,c=i*37,d=~b,e=13,f=99,word=b;
  const uint64_t *p=i%7?&word:0;
  for(unsigned kind=0;kind<3;++kind){
   effects=17;uint64_t expected=kind==0?original_wide(a,b,c,d,e,f):kind==1?original_wide_pointer(p,a,b,c,d,e):original_size_register(p,i%11,a,b,c,d),saved=effects;
   effects=17;uint64_t actual=kind==0?wide(a,b,c,d,e,f):kind==1?wide_pointer(p,a,b,c,d,e):size_register(p,i%11,a,b,c,d);
   if(actual!=expected || effects!=saved || word!=b)return 3;++cases;
  }
 }
 printf("wide_complete_calls=%u source_effects_match=%u errors=0\n",cases,cases);return 0;
}
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);p.add_argument('--packet-plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True)
 def run(argv,quiet=False):
  r=subprocess.run(list(map(str,argv)),capture_output=True,text=True,check=True)
  if not quiet:print(r.stdout+r.stderr,end='')
  return r
 (o/'source.c').write_text(SOURCE)
 run(['clang-18','-O2','-g','-fno-unroll-loops','-emit-llvm','-c',o/'source.c','-o',o/'source.bc'])
 text=run(['llvm-dis-18',o/'source.bc','-o','-'],quiet=True).stdout
 # Test-only ABI declarations; no product annotation is added.
 next_id=max(map(int,re.findall(r'^!(\d+) =',text,re.M)))+1
 for name,count in [('size_register',1),('size_packet',4)]:
  scope=re.search(r'^define .*?@'+name+r'\(.*?!dbg !(\d+)',text,re.M).group(1)
  pattern=r'^(!\d+ = !DILocalVariable\(name: "p", arg: 1, scope: !'+scope+r',.*?)\)$'
  text,n=re.subn(pattern,lambda m:m[1]+', annotations: !'+str(next_id)+')',text,flags=re.M);assert n==1
  text+='\n!'+str(next_id)+' = !{!'+str(next_id+1)+'}\n!'+str(next_id+1)+' = !{!"btf_decl_tag", !"arg:sz:'+str(count)+'"}\n';next_id+=2
 (o/'tagged.ll').write_text(text)
 r=run(['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-bounded-loop-callbacks,verify','-S',o/'tagged.ll','-o',o/'after.ll'])
 for name in ['wide','wide_pointer','size_register']:assert 'bounded_loop_callback '+name+' ' in r.stderr
 for name in ['size_packet','pointers']:assert 'bounded_loop_callback '+name+' ' not in r.stderr
 after=(o/'after.ll').read_text()
 for name in ['size_packet','pointers']:
  body=lambda t:re.sub(r'!\d+|#\d+','ID',re.sub(r';[^\n]*','',re.search(r'^define [^\n]*@'+name+r'\(.*?^}',t,re.M|re.S).group()))
  assert body(text)==body(after),name
 host=after.replace('inttoptr (i64 181 to ptr)','@host_bpf_loop')+'\ndeclare i64 @host_bpf_loop(i32,ptr,ptr,i64)\n'
 (o/'host.ll').write_text(host)
 # Both arms observe the same effect counter. Keep the definition in one arm.
 run(['llvm-extract-18','--glob=effects','--delete',o/'source.bc','-o',o/'before-external.bc'])
 run(['clang-18','-O2','-c',o/'before-external.bc','-o',o/'before.o'])
 run(['llvm-objcopy-18',*sum((['--redefine-sym',name+'=original_'+name] for name in ['wide','wide_pointer','size_register','size_packet','pointers']),[]),o/'before.o'])
 run(['clang-18','-O2','-c',o/'host.ll','-o',o/'after.o'])
 (o/'control.c').write_text(CONTROL);run(['clang-18','-O2',o/'control.c',o/'before.o',o/'after.o','-o',o/'control']);run([o/'control'])
 run(['opt-18','-mtriple=bpf','-load-pass-plugin='+str(a.packet_plugin.resolve()),'-passes=ebpfos-scalar-arg-packets,verify','-S',o/'after.ll','-o',o/'packet.ll'])
 packed=(o/'packet.ll').read_text();assert '!"arg:sz:2"' in packed
 for name in ['wide','wide_pointer','size_register']:
  definition=re.search(r'^define .*?@'+name+r'\.bounded\.step\((.*?)\)',packed,re.M).group(1)
  assert len(definition.split(','))<=5
 print('wide_positive_interfaces=3 protected_size_relation=1 refused_interfaces=2 errors=0')
if __name__=='__main__':main()
