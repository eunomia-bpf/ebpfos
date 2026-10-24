#!/usr/bin/env python3
"""Host compiler controls: HEADER_DIRECTORY OUTPUT_DIRECTORY [REPOSITORY]."""
from pathlib import Path
import subprocess,json,re,sys
header=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True);commands=[]
repository=Path(sys.argv[3]).resolve()if len(sys.argv)>3 else Path(__file__).resolve().parents[3]
w=out;raw=out
def run(label,a):
 a=list(map(str,a));p=subprocess.run(a,capture_output=True);(out/(label+'.log')).write_bytes(p.stdout+p.stderr);commands.append(dict(label=label,argv=a,rc=p.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2));p.check_returncode();return p.stdout
driver=r'''#include "HEADER_PATH"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char**argv){
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic d;auto m=parseIRFile(argv[1],d,c);if(!m){d.print(argv[0],errs());return 3;}
 LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;PassBuilder pb;pb.registerModuleAnalyses(ma);pb.registerCGSCCAnalyses(ca);pb.registerFunctionAnalyses(fa);pb.registerLoopAnalyses(la);pb.crossRegisterProxies(la,fa,ca,ma);
 unsigned nestedParents=0;
 for(Function &f:*m){if(f.isDeclaration())continue;auto &li=fa.getResult<LoopAnalysis>(f);auto ls=li.getLoopsInPreorder();if(ls.size()!=1){auto&se=fa.getResult<ScalarEvolutionAnalysis>(f);for(Loop*l:ls)if(!l->getSubLoops().empty()){if(!ebpfos::multidigitInductions(*l,&se).empty())return 9;++nestedParents;}continue;}auto*l=ls.front();auto&se=fa.getResult<ScalarEvolutionAnalysis>(f);auto*max=dyn_cast<SCEVConstant>(se.getConstantMaxBackedgeTakenCount(l));auto finite=ebpfos::finiteMemoryLoopStateBits(*l);unsigned bits=max?max->getAPInt().getActiveBits():finite.value_or(0);if(bits && !ebpfos::FiniteMemoryLoopIterators::lower(f,*l,bits,fa.getResult<DominatorTreeAnalysis>(f),li,atoi(argv[3]),nullptr,&se))return 4;fa.invalidate(f,PreservedAnalyses::none());}
 if(!nestedParents)return 10;
 if(verifyModule(*m,&errs()))return 5;
 unsigned narrow=0;
 for(Function &f:*m)for(BasicBlock &block:f)for(PHINode &phi:block.phis()) {
  if(!phi.getType()->isIntegerTy()||phi.getType()->getIntegerBitWidth()>=32)continue;
  for(unsigned n=0;n<phi.getNumIncomingValues();++n)if(phi.getIncomingBlock(n)->getName()=="loop.resume") {
   auto *truncate=dyn_cast<TruncInst>(phi.getIncomingValue(n));
   auto *keep=truncate?dyn_cast<IntrinsicInst>(truncate->getOperand(0)):nullptr;
   if(!keep||keep->getIntrinsicID()!=Intrinsic::bpf_passthrough)return 7;
   ++narrow;
  }
 }
 if(narrow<2)return 8;
 errs()<<"narrow_affine_normalizations="<<narrow<<'\n';
 unsigned normalized=0;
 SmallVector<CallInst *,8> identities;
 for(Function &f:*m)for(Instruction &i:instructions(f))if(auto *call=dyn_cast<IntrinsicInst>(&i);call && call->getIntrinsicID()==Intrinsic::bpf_passthrough)identities.push_back(call);
 for(CallInst *call:identities){call->replaceAllUsesWith(call->getArgOperand(1));call->eraseFromParent();++normalized;}
 errs()<<"host_identity_lowering count="<<normalized<<'\n';std::error_code e;raw_fd_ostream out(argv[2],e,sys::fs::OF_None);if(e)return 6;WriteBitcodeToFile(*m,out);
}
'''.replace('HEADER_PATH',str(header/'finite_memory_loop_iterators.h'))
(out/'control-driver.cpp').write_text(driver)
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True).split()
run('control-driver-build',['clang++-18','-O1',*flags,'-std=c++17','-I'+str(repository/'kernel/tools/lib'),out/'control-driver.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',out/'controls'])
(out/'source.c').write_text('''
typedef unsigned long word;
__attribute__((noinline)) word increasing(word seed, unsigned limit, const unsigned char *p){word total=0;for(word i=seed, n=0;n<limit;n++,i+=3)total+=i^p[n&255];return total;}
__attribute__((noinline)) word descending(word seed, unsigned limit, unsigned char *p){word total=0;for(word i=seed, n=0;n<limit;n++,i-=7){total+=i^p[n&255];p[n&255]^=i;}return total;}
__attribute__((noinline)) unsigned narrow(unsigned seed, unsigned limit, const unsigned char *p){unsigned total=0;for(unsigned i=seed,n=0;n<limit;n++,i+=0x80000001U)total+=i^p[n&255];return total;}
__attribute__((noinline)) unsigned byte_state(unsigned char seed,unsigned limit,const unsigned char*p){unsigned total=0;unsigned char i=seed;for(unsigned n=0;n<limit;n++,i+=131)total+=i^p[n&255];return total;}
__attribute__((noinline)) unsigned short_state(unsigned short seed,unsigned limit,const unsigned char*p){unsigned total=0;unsigned short i=seed;for(unsigned n=0;n<limit;n++,i-=32769)total+=i^p[n&255];return total;}
__attribute__((noinline)) unsigned nested(unsigned n,unsigned m,unsigned char*p){unsigned total=0;for(unsigned i=0;i<n;i++)for(unsigned j=0;j<m;j++){unsigned k=(i+j)&255;total+=p[k];p[k]^=total;}return total;}
''')
run('compile',['clang-18','-O1','-g','-fno-unroll-loops','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
# All three source loops have a finite modular state; tiny compiler digit
# widths force repeated carries, including several levels, in a short test.
for width in [3,7,11,23]:
 run('transform-'+str(width),[out/'controls',out/'source.bc',out/('after-'+str(width)+'.bc'),width])
run('original-host',['clang-18','-O1','-fno-unroll-loops',out/'source.c','-c','-o',out/'original.o'])
(out/'host.c').write_text('''
#include <stdio.h>
#include <stdint.h>
extern unsigned long increasing(unsigned long,unsigned,const unsigned char*);
extern unsigned long descending(unsigned long,unsigned,unsigned char*);
extern unsigned narrow(unsigned,unsigned,const unsigned char*);
extern unsigned byte_state(unsigned char,unsigned,const unsigned char*);
extern unsigned short_state(unsigned short,unsigned,const unsigned char*);
struct iterator{int current,end;};
int bpf_iter_num_new(struct iterator*p,int start,int end){p->current=start-1;p->end=end;return 0;}
int*bpf_iter_num_next(struct iterator*p){if(p->current+1>=p->end)return 0;return ++p->current,&p->current;}
void bpf_iter_num_destroy(struct iterator*p){p->current=p->end=0;}
int main(void){uint64_t state=1;for(unsigned n=0;n<4096;n++){unsigned char data[256];for(unsigned j=0;j<256;j++){state^=state<<13;state^=state>>7;state^=state<<17;data[j]=state;}unsigned count=n<1100?n:n%1100;printf("%lu:%lu:%u:%u:%u:",increasing(state,count,data),descending(state,count,data),narrow(state,count,data),byte_state(state,count,data),short_state(state,count,data));for(unsigned j=0;j<256;j++)printf("%02x",data[j]);puts("");}}
''')
run('original-build',['clang-18','-O1',out/'original.o',out/'host.c','-o',out/'original'])
expected=run('original-run',[out/'original'])
for width in [3,7,11,23]:
 run('build-'+str(width),['clang-18','-O1','-Wno-override-module',out/('after-'+str(width)+'.bc'),out/'host.c','-o',out/('after-'+str(width))])
 actual=run('run-'+str(width),[out/('after-'+str(width))]);assert actual==expected,width
(out/'summary.json').write_text(json.dumps(dict(widths=[3,7,11,23],cases=5,inputs=4096,host_pairs=81920,equal=True),indent=2));print('MULTIDIGIT_HOST_PASS pairs=81920')

# Exercise the real default radix boundary as well as repeated small carries.
text=(out/'host.c').read_text().replace('int main(void)', 'int main(void)').replace('n<4096','n<4').replace('n<1100?n:n%1100','8388607+n')
(out/'boundary-host.c').write_text(text)
expected=run('boundary-original-build',['clang-18','-O1',out/'original.o',out/'boundary-host.c','-o',out/'boundary-original'])
expected=run('boundary-original-run',[out/'boundary-original'])
for width in [11,23]:
 run('boundary-build-'+str(width),['clang-18','-O1','-Wno-override-module',out/('after-'+str(width)+'.bc'),out/'boundary-host.c','-o',out/('boundary-'+str(width))])
 assert run('boundary-run-'+str(width),[out/('boundary-'+str(width))])==expected,width
print('MULTIDIGIT_CARRY_BOUNDARIES_PASS pairs=40')
