// SPDX-License-Identifier: GPL-2.0-only
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/Module.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Analysis/LoopInfo.h>
#include <llvm/IR/Dominators.h>
using namespace llvm;
int main(int argc,char **argv){
 outs()<<"path,function,loads,stores,volatile_loads,atomics,inline_assembly,native_calls,helper_calls,loops\n";
 for(int n=1;n<argc;++n){LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[n],error,c);if(!m)return 2;
  for(auto &f:*m){if(f.isDeclaration()||(f.getName()!="cputime_adjust"&&f.getName()!="vruntime_eligible"))continue;
   unsigned loads=0,stores=0,vol=0,atom=0,assembly=0,native=0,helpers=0;
   for(auto &i:instructions(f)){if(auto *l=dyn_cast<LoadInst>(&i)){++loads;vol+=l->isVolatile();}stores+=isa<StoreInst>(i);atom+=isa<AtomicRMWInst,AtomicCmpXchgInst>(i);
    if(auto *call=dyn_cast<CallBase>(&i)){assembly+=call->isInlineAsm();native+=call->getMetadata("ebpfos.native.entry")!=nullptr;helpers+=call->getCalledFunction()&&call->getCalledFunction()->getName()=="digit_quotient";}}
   DominatorTree dt(f);LoopInfo li(dt);outs()<<argv[n]<<','<<f.getName()<<','<<loads<<','<<stores<<','<<vol<<','<<atom<<','<<assembly<<','<<native<<','<<helpers<<','<<std::distance(li.begin(),li.end())<<'\n';
  }
 }
}
