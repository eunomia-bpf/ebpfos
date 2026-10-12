#!/usr/bin/env python3
"""Scoped host producer/consumer controls; no admission or execution claim."""
import argparse,csv,gzip,re,subprocess
from pathlib import Path

SOURCE='''typedef unsigned long word;
__attribute__((noinline)) word bounded(word n){return n/3;}
__attribute__((noinline)) word unproved(word n){return n-1;}
extern word unknown(word);
word use_bound(void *a,const void *b,word n){__builtin_memcpy(a,b,n);word r=bounded(n);__builtin_memset((char*)a+(n-r),0,r);return r;}
word wrong_input(void *a,const void *b,word n){__builtin_memcpy(a,b,n);word r=bounded(n+1);__builtin_memset((char*)a+(n-r),0,r);return r;}
word no_bound(void *a,const void *b,word n){__builtin_memcpy(a,b,n);word r=unproved(n);__builtin_memset((char*)a+(n-r),0,r);return r;}
word unavailable(void *a,const void *b,word n){__builtin_memcpy(a,b,n);word r=unknown(n);__builtin_memset((char*)a+(n-r),0,r);return r;}
'''

def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--tool',type=Path,required=True)
 p.add_argument('--real-ir',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);rows=[]
 def run(name,args):
  r=subprocess.run(list(map(str,args)),capture_output=True,text=True)
  with gzip.open(a.out/(name+'.log.gz'),'wt') as f:f.write(r.stdout+r.stderr)
  r.check_returncode();return r.stderr
 def add_binding(text):
  key='!ebpfos.koperation.bindings = !{'
  if key in text:text=text.replace(key,key+'!99999, ')
  else:text+='\n!ebpfos.koperation.bindings = !{!99999}\n'
  return text+'\n!99999 = !{!"buffer_stosb", i32 101}\n'
 (a.out/'source.c').write_text(SOURCE)
 run('compile',['clang-18','-O1','-g','-emit-llvm','-S',a.out/'source.c','-o',a.out/'source.ll'])
 (a.out/'bound.ll').write_text(add_binding((a.out/'source.ll').read_text()))
 log=run('generic',[a.tool,a.out/'bound.ll',a.out/'output.ll'])
 for name,expected in [('use_bound',True),('wrong_input',False),('no_bound',False),('unavailable',False)]:
  selected='BUFFER_SUFFIX_SET '+name+'\n' in log;assert selected==expected,(name,log)
  rows.append(['generic',name,int(expected),int(selected)])
 real=a.real_ir.read_text()
 cases={
  'real':(real,True),
  'wrong-call-input':(real.replace('i64 %2, ptr %0, ptr %5)','i64 0, ptr %0, ptr %5)'),False),
  'overwritten-normal-count':(real.replace('poison, i64 %7, 0','poison, i64 -1, 0'),False),
  'overwritten-fault-count':(real.replace('poison, i64 %2, 0','poison, i64 -1, 0'),False),
  'unbound-protected-target':(real.replace('!ebpfos.asm.protected-call !7797','!ebpfos.asm.protected-call !1700'),False),
 }
 for name,(text,expected) in cases.items():
  assert name=='real' or text!=real,name
  source=a.out/(name+'.ll');source.write_text(add_binding(text))
  log=run(name,[a.tool,source,a.out/(name+'-output.ll')])
  selected='BUFFER_SUFFIX_SET _copy_from_user\n' in log
  assert selected==expected,(name,log)
  rows.append(['real source transport',name,int(expected),int(selected)])
 # Argument attributes follow ordinary LLVM argument removal; an index on
 # the function would instead identify the wrong surviving scalar input.
 (a.out/'remap.ll').write_text('target triple = "x86_64-unknown-linux-gnu"\n'
  'define internal i64 @helper(i64 %dead,i64 %n,i64 %other) { %r=udiv i64 %n,3\n ret i64 %r }\n'
  'define i64 @caller(i64 %a,i64 %n,i64 %b) { %r=call i64 @helper(i64 %a,i64 %n,i64 %b)\n ret i64 %r }\n')
 run('remap-summary',[a.tool,a.out/'remap.ll',a.out/'remap-summary.ll'])
 run('remap',['opt-18','-passes=deadargelim,verify','-S',a.out/'remap-summary.ll','-o',a.out/'remap-output.ll'])
 definition=next(line for line in (a.out/'remap-output.ll').read_text().splitlines() if line.startswith('define internal i64 @helper'))
 assert re.search(r'@helper\(i64 "ebpfos.result.unsigned-bound" %n\)',definition),definition
 rows.append(['argument transport','dead argument removal',1,1])
 with (a.out/'controls.csv').open('w',newline='') as f:
  writer=csv.writer(f,lineterminator='\n');writer.writerow(['scope','case','expected','selected']);writer.writerows(rows)
 print('UNSIGNED_RESULT_HOST cases='+str(len(rows))+' all_expected=1')
if __name__=='__main__':main()
