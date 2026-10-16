#!/usr/bin/env python3
"""Literal record inputs expose real initializer values without a new ABI."""
import argparse, json, subprocess, os
from pathlib import Path
SOURCE = r'''
typedef unsigned long word;
struct row { unsigned short flags, bit; word value; };
const struct row first[]={{1,3,17},{0,0,0}},second[]={{1,7,29},{0,0,0}};
struct row mutable[]={{1,3,17},{0,0,0}};
extern const struct row missing[];
__attribute__((weak)) const struct row weak_rows[]={{1,3,17},{0,0,0}};
const struct row large[65]={{1,3,17}};
struct big { word words[9]; }; const struct big big_rows[2]={0};
struct pointers { void *pointer; word value; }; const struct pointers pointer_rows[2]={0};
static volatile word observation;
__attribute__((noinline)) word leaf(const struct row *p) { return p->value ^ observation; }
__attribute__((noinline)) word wide_record(const struct big *p) { return p->words[0]; }
__attribute__((noinline)) word pointer_record(const struct pointers *p) { return p->value; }
__attribute__((noinline)) word writer(struct row *p) { return ++p->value; }
extern word unknown(word);
__attribute__((noinline)) word called(const struct row *p) { return unknown(p->value); }
word controls(const struct row *dynamic) {
 word n=leaf(first)+leaf(first)+leaf(second);
 n+=leaf(mutable)+leaf(missing)+leaf(weak_rows)+leaf(large)+leaf(dynamic)+leaf(first+1);
 n+=wide_record(big_rows)+pointer_record(pointer_rows)+writer((struct row *)first)+called(first);
 return n;
}
'''
CHECK = r'''
#include "idioms/constant_pointer_arguments.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/IR/Verifier.h"
using namespace llvm;
int main(int argc,char **argv) {
 LLVMContext context;SMDiagnostic error;auto m=parseIRFile(argv[1],error,context);if(!m)return 1;
 unsigned bound=ebpfos::specializeConstantPointerArguments(*m,false,true);
 unsigned inlined=ebpfos::inlineConstantRecordArguments(*m);
 if(StringRef(argv[3])=="native" && (bound || inlined))return 9;
 if(StringRef(argv[3])=="controls") {
  if(bound!=2 || inlined!=3)return 2;
  unsigned dynamic=0;for(Instruction &i:instructions(m->getFunction("controls")))
   if(auto *c=dyn_cast<CallInst>(&i);c && c->getCalledFunction()==m->getFunction("leaf"))++dynamic;
  if(dynamic!=6)return 3;
  if(!m->getFunction("writer") || !m->getFunction("called"))return 4;
 }
 if(ebpfos::specializeConstantPointerArguments(*m,false,true) || ebpfos::inlineConstantRecordArguments(*m))return 5;
 for(Function &f:*m)if(f.hasFnAttribute("ebpfos.constant.record.input"))return 6;
 if(verifyModule(*m,&errs()))return 7;
 std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);
 outs()<<"bound="<<bound<<" inlined="<<inlined<<" idempotent\n";
}
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,argv,env=None):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True,env=env)
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(label=label,argv=argv,rc=r.returncode))
  (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode()
 (a.out/'source.c').write_text(SOURCE);(a.out/'check.cpp').write_text(CHECK)
 root=Path(__file__).resolve().parents[1];repo=root.parents[1]
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True).split()
 run('build',['clang++-18',*flags,'-std=c++17','-I'+str(root),'-I'+str(repo/'kernel/tools/lib'),'-I'+str(repo/'kernel/tools/include'),a.out/'check.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',a.out/'check'])
 run('frontend',['clang-18','-O2','-g','-Xclang','-disable-llvm-passes','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'frontend.bc'])
 run('source',['opt-18','-passes=function(mem2reg,instcombine,simplifycfg),cgscc(function-attrs),verify',a.out/'frontend.bc','-o',a.out/'source.bc'])
 run('controls',[a.out.resolve()/'check',a.out/'source.bc',a.out/'after.bc','controls'])
 # The same real record-input family must retain a deferred native call's
 # original interface. An alias names the source; it grants no import.
 (a.out/'native.def').write_text('NATIVE_FUNCTION(native_leaf, native_leaf, 0)\nNATIVE_ALIAS(leaf, native_leaf)\n')
 run('native-boundary',[a.out.resolve()/'check',a.out/'source.bc',a.out/'native.bc','native'],
     env=dict(os.environ,EBPFOS_NATIVE_SET=str((a.out/'native.def').resolve())))
 run('native-unchanged',['llvm-diff-18',a.out/'source.bc',a.out/'native.bc'])

 (a.out/'summary.json').write_text(json.dumps(dict(bound_tables=2,inlined_calls=3,dynamic_leaf_calls_retained=6,excluded_calls=10,idempotent=True,kvm_claim=False),indent=2)+'\n')
 print((a.out/'summary.json').read_text())
if __name__=='__main__':main()
