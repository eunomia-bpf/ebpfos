#!/usr/bin/env python3
"""Full indexed-write calls across source ranges and codec refusal shapes."""
import argparse,gzip,json,re,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def run(label,argv):
  completed=subprocess.run(list(map(str,argv)),capture_output=True)
  (a.out/(label+'.log.gz')).write_bytes(gzip.compress(completed.stdout+completed.stderr));completed.check_returncode()
  return completed.stdout.decode(),completed.stderr.decode()
 source='typedef unsigned long word;\n'
 names=[]
 for count in [16,32,64,128,63]:
  name='write'+str(count);names.append(name)
  source+='''__attribute__((noinline)) int NAME(char *p,word size,word value,word mask) {
   for(word n=COUNT;n;--n) {
    if(n<size)p[n-1]=(mask&1)?'x':(value&1)?'1':'0';
    value>>=1;mask>>=1;
   }
   p[COUNT]=0;return COUNT;
  }
  '''.replace('NAME',name).replace('COUNT',str(count))
 source+='''__attribute__((noinline)) int variable(char *p,word size,word value,word mask) {
  for(word n=size;n;--n){if(mask&1)p[n-1]='x';else if(value&1)p[n-1]='1';else p[n-1]='0';value>>=1;mask>>=1;}
  return 0;
 }
 __attribute__((noinline)) int guarded(char *p,word size,word value,word mask) {
  if(!p)return 123;
  for(word n=64;n;--n){if(n<size)p[n-1]=(mask&1)?'x':(value&1)?'1':'0';value>>=1;mask>>=1;}
  p[64]=0;return 64;
 }
 ''';names.append('guarded')
 (a.out/'source.c').write_text(source)
 run('source',['clang-18','-O1','-g','-fno-unroll-loops','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 _,log=run('lower',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-bounded-loop-callbacks,verify','-S',a.out/'source.bc','-o',a.out/'after.ll'])
 for count,bits in [(16,4),(32,5),(64,6),(128,7)]:assert f'loop_integer_storage write{count} bits={bits} base=1' in log,log
 assert 'loop_integer_storage write63 ' not in log and 'loop_integer_storage variable ' not in log,log
 text=(a.out/'after.ll').read_text()
 # A source NULL guard excludes the unconditional writer ABI. Its own guard
 # and source return remain in the cut; this is not inferred non-null memory.
 definition=re.search(r'^define .*@guarded\(.*$',text,re.M).group();scope=re.search(r'!dbg !(\d+)',definition).group(1)
 formal=next(line for line in text.splitlines() if '!DILocalVariable' in line and 'arg: 1,' in line and 'scope: !'+scope+',' in line)
 assert 'annotations:' not in formal,formal
 host=text.replace('inttoptr (i64 181 to ptr)','@host_bpf_loop')+'\ndeclare i64 @host_bpf_loop(i32,ptr,ptr,i64)\n'
 (a.out/'host.ll').write_text(host)
 run('before',['clang-18','-O2','-c',a.out/'source.bc','-o',a.out/'before.o'])
 run('rename',['llvm-objcopy-18',*[part for name in names+['variable'] for part in ['--redefine-sym',name+'=before_'+name]],a.out/'before.o'])
 run('after',['clang-18','-O2','-c',a.out/'host.ll','-o',a.out/'after.o'])
 decl=''.join('extern int '+prefix+name+'(char*,word,word,word);\n' for name in names for prefix in ['', 'before_'])
 control='''#include <stdio.h>
 #include <string.h>
 typedef unsigned long word;
 DECL
 word host_bpf_loop(unsigned n,word (*callback)(unsigned,void*),void *ctx,word flags) {
  if(flags || n>8388608)return -7;for(unsigned i=0;i<n;++i)if(callback(i,ctx))return i+1;return n;
 }
 typedef int (*Fn)(char*,word,word,word);
 int main(void){Fn before[]={BEFORE},after[]={AFTER};unsigned calls=0;
  for(unsigned k=0;k<6;++k)for(unsigned i=0;i<128;++i){
   unsigned char a[160],b[160];for(unsigned j=0;j<160;++j)a[j]=(i*37+j*13)&255;memcpy(b,a,160);
   word size=i%4==0?0:i%4==1?~0UL:i%81;word value=0xfab7631db2419UL*i,mask=0x361234ba7896UL*i;
   int x=before[k]((char*)a,size,value,mask),y=after[k]((char*)b,size,value,mask);
   if(x!=y || memcmp(a,b,160))return 3;++calls;
  }
  if(before_guarded(0,64,1,0)!=guarded(0,64,1,0))return 4;
  printf("COMPLETE_CALLS,%u,NULL_SOURCE_RETURNS,1,errors,0\\n",calls);return 0;
 }
 '''.replace('DECL',decl).replace('BEFORE',','.join('before_'+name for name in names)).replace('AFTER',','.join(names))
 (a.out/'control.c').write_text(control)
 run('link',['clang-18','-O2',a.out/'control.c',a.out/'before.o',a.out/'after.o','-o',a.out/'control'])
 output,_=run('execute',[a.out/'control']);assert 'COMPLETE_CALLS,768,NULL_SOURCE_RETURNS,1,errors,0' in output,output
 (a.out/'summary.json').write_text(json.dumps(dict(complete_calls=768,null_source_returns=1,power_of_two_intervals=4,nonpower_refused=True,variable_start_refused=True)))
 print(output,end='')
if __name__=='__main__':main()
