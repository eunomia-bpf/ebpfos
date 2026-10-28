"""Header exits retain source values and balanced nested iterator cleanup."""

import argparse

import json

from pathlib import Path

import subprocess

commands=[]

def run(label,argv):
    argv=list(map(str,argv));result=subprocess.run(argv,capture_output=True,text=True)
    (args.out/(label+'.log')).write_text(result.stdout+result.stderr)
    commands.append(dict(argv=argv,rc=result.returncode))
    (args.out/'commands.json').write_text(json.dumps(commands,indent=2))
    result.check_returncode();return result.stdout

scan='''define i8 @NAME(ptr %p,i8 %start) {
entry: br label %head
head:
 %i=phi i8 [%start,%entry],[%next,%latch]
 %index=zext i8 %i to i64
 %address=getelementptr i8,ptr %p,i64 %index
 %value=load VOLATILEi8,ptr %address
 %zero=icmp eq i8 %value,0
 br i1 %zero,label %latch,label %exit
latch:
 %next=add i8 %i,3
 br label %headPROGRESS
exit:
 %found=phi i8 [%i,%head]
 ret i8 %found
}
'''

text='target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "x86_64-unknown-linux-gnu"\n'

control=r'''#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <set>
extern "C" unsigned char scan(const unsigned char*,unsigned char);
extern "C" int search(const unsigned*,unsigned char,unsigned);
static std::set<void*> active;
extern "C" int bpf_iter_num_new(void *p,int begin,int end){
 if(!active.insert(p).second)std::abort();int *s=(int*)p;s[0]=begin;s[1]=end;return 0;
}
extern "C" int *bpf_iter_num_next(void *p){
 if(!active.count(p))std::abort();int*s=(int*)p;
 if(s[0]>=s[1])return nullptr;++s[0];return s;
}
extern "C" void bpf_iter_num_destroy(void *p){if(active.erase(p)!=1)std::abort();}
int main(){unsigned char data[256]{};unsigned array[128];unsigned cases=0;
 for(unsigned start=0;start<256;++start)for(unsigned visits=0;visits<256;++visits){
  unsigned target=(start+3*visits)&255;data[target]=1;
  unsigned result=scan(data,start);if(result!=target||!active.empty())return 3;
  data[target]=0;++cases;
 }
 for(unsigned n=0;n<=128;++n)for(unsigned key=0;key<388;++key){
  for(unsigned i=0;i<128;++i)array[i]=i*3;
  unsigned result=search(array,(unsigned char)n,key);
  if(result!=(key%3==0&&key/3<n)||!active.empty())return 4;++cases;
 }
 std::printf("cases=%u balanced=1\n",cases);
}
'''

counts={}

executions=[]


def main():
    global args, arm, counts, executable, flags, line, name, output, parser, progress, root, text, value, volatile
    parser=argparse.ArgumentParser()
    for name in ['before-root','after-root','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    for name,volatile,progress in [('scan','',True),('volatile_scan','volatile ',True),('no_progress','',False)]:
        text+=scan.replace('NAME',name).replace('VOLATILE',volatile).replace('PROGRESS',', !llvm.loop !0'if progress else'')
    text+='''define i8 @nondominating(ptr %p,i8 %start,i1 %choose) {
entry: br label %head
head:
 %i=phi i8 [%start,%entry],[%next,%latch]
 br i1 %choose,label %test,label %latch
test:
 %index=zext i8 %i to i64
 %address=getelementptr i8,ptr %p,i64 %index
 %value=load i8,ptr %address
 %zero=icmp eq i8 %value,0
 br i1 %zero,label %latch,label %exit
latch:
 %next=add i8 %i,3
 br label %head,!llvm.loop !0
exit: ret i8 %i
}
!0=distinct !{!0,!1}
!1=!{!"llvm.loop.mustprogress"}
'''
    (args.out/'scan.ll').write_text(text)
    (args.out/'search.ll').write_text('''define i32 @search(ptr %p,i8 %n,i32 %key) {
entry: br label %outer
outer:
 %left=phi i8 [0,%entry],[%advance,%latch]
 %right=phi i8 [%n,%entry],[%r,%latch]
 %more=icmp ult i8 %left,%right
 br i1 %more,label %inner,label %exit
inner:
 %r=phi i8 [%right,%outer],[%mid,%shrink]
 %sum=add i8 %left,%r
 %mid=lshr i8 %sum,1
 %index=zext i8 %mid to i64
 %address=getelementptr i32,ptr %p,i64 %index
 %value=load i32,ptr %address
 %less=icmp ult i32 %value,%key
 br i1 %less,label %latch,label %test
test:
 %greater=icmp ugt i32 %value,%key
 br i1 %greater,label %shrink,label %found
shrink:
 %remain=icmp ult i8 %left,%mid
 br i1 %remain,label %inner,label %exit,!llvm.loop !0
latch:
 %advance=add i8 %mid,1
 br label %outer,!llvm.loop !0
found: br label %exit
exit:
 %result=phi i32 [0,%outer],[0,%shrink],[1,%found]
 ret i32 %result
}
!0=distinct !{!0,!1}
!1=!{!"llvm.loop.mustprogress"}
''')
    run('join',['llvm-link-18',args.out/'scan.ll',args.out/'search.ll','-o',args.out/'source.bc'])
    (args.out/'control.cpp').write_text(control)
    flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','all'],text=True).split()
    for arm,root in [('before',args.before_root),('after',args.after_root)]:
        executable=args.out/(arm+'-lower')
        run(arm+'-build',['clang++-18','-O1',*flags,'-std=c++17',
            '-DLOOP_HEADER="'+str(root/'tools/componentizer/idioms/finite_memory_loop_iterators.h')+'"',
            Path(__file__).with_suffix('.cpp'),'-o',executable])
        output=run(arm+'-lower',[executable,args.out/'source.bc',args.out/(arm+'-target.bc'),args.out/(arm+'-host.bc')])
        counts[arm]={name:int(value)for name,value in(line.split('\t')for line in output.splitlines())}
        assert counts[arm]['scan']==(arm=='after'),counts
        for name in ['volatile_scan','no_progress','nondominating']:
            assert counts[arm][name]==0,(arm,name,counts)
        run(arm+'-native',['clang++-18','-O2',args.out/(arm+'-host.bc'),args.out/'control.cpp','-o',args.out/(arm+'-native')])
        executions.append(run(arm+'-execute',[args.out/(arm+'-native')]))
    run('original-native',['clang++-18','-O2',args.out/'source.bc',args.out/'control.cpp','-o',args.out/'original-native'])
    assert run('original-execute',[args.out/'original-native'])==executions[0]==executions[1]
    assert counts['after']['search']>counts['before']['search'],counts
    (args.out/'summary.json').write_text(json.dumps(dict(counts=counts,native=executions[1],exclusions=3),indent=2))
    print(executions[1],end='')
