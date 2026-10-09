// SPDX-License-Identifier: GPL-2.0-only
#include "pointer_representation_stores.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 2;}
  for(Function &function:*module)if(!function.isDeclaration()) {
    unsigned stores=0,closed=0;
    for(Instruction &instruction:instructions(function))
      if(auto *store=dyn_cast<StoreInst>(&instruction);
          store && store->getValueOperand()->getType()->isPointerTy()) {
        ++stores;closed+=ebpfos::pointerRepresentationStore(*store);
      }
    outs()<<function.getName()<<" "<<stores<<" "<<closed<<"\n";
  }
}
