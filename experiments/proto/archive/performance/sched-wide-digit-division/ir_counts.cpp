// SPDX-License-Identifier: GPL-2.0-only
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
int main(int argc,char **argv){
 outs()<<"form,loads,stores,volatile_loads,atomic,inline_assembly,native_calls,arithmetic_calls,blocks\n";
 for(int n=1;n<argc;++n){LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[n],error,context);if(!module)return 2;auto *source=module->getFunction("cputime_adjust");if(!source)return 3;unsigned loads=0,stores=0,vol=0,atom=0,assembly=0,native=0,arithmetic=0;
  for(auto &i:instructions(source)){
   if(auto *load=dyn_cast<LoadInst>(&i)){++loads;vol+=load->isVolatile();}
   stores+=isa<StoreInst>(i);atom+=isa<AtomicRMWInst,AtomicCmpXchgInst>(i);
   if(auto *call=dyn_cast<CallBase>(&i)){assembly+=call->isInlineAsm();native+=call->getMetadata("ebpfos.native.entry")!=nullptr;arithmetic+=call->getCalledFunction() && call->getCalledFunction()->getName()=="digit_quotient";}
  }
  outs()<<argv[n]<<','<<loads<<','<<stores<<','<<vol<<','<<atom<<','<<assembly<<','<<native<<','<<arithmetic<<','<<source->size()<<'\n';
 }
}
