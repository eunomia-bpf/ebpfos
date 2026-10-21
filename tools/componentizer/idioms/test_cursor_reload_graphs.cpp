// SPDX-License-Identifier: GPL-2.0-only
#include "address_value_arguments.h"
#include "../component_link/promoted_pointer_debug.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char**argv) {
  if(argc!=2)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module)return 3;
  // Model the optimized debug spelling observed in canonical memparse.
  // This changes descriptions only, without changing executable accesses.
  DIBuilder debug(*module,false);
  for(Function &function:*module)if(function.getName().starts_with("local_")) {
    SmallVector<DbgVariableIntrinsic*,4> declarations;
    for(Instruction &instruction:instructions(function))
      if(isa<DbgDeclareInst>(instruction) || isa<DbgAssignIntrinsic>(instruction))
        declarations.push_back(cast<DbgVariableIntrinsic>(&instruction));
    for(auto *declare:declarations) {
      auto *address=isa<DbgDeclareInst>(declare) ? cast<DbgDeclareInst>(declare)->getAddress() :
          cast<DbgAssignIntrinsic>(declare)->getAddress();
      SmallVector<uint64_t,4> expression{dwarf::DW_OP_deref};
      if(function.getName()=="local_offset")expression={dwarf::DW_OP_plus_uconst,1,dwarf::DW_OP_deref};
      if(function.getName()=="local_double_deref")expression.push_back(dwarf::DW_OP_deref);
      if(function.getName()=="local_wrong_size")
        cast<AllocaInst>(address)->setAllocatedType(Type::getInt128Ty(context));
      debug.insertDbgValueIntrinsic(address,declare->getVariable(),
          DIExpression::get(context,expression),declare->getDebugLoc(),declare);
      declare->eraseFromParent();
    }
  }
  component_link::PointerSourceDescriptions sources(*module);
  for(Function&function:*module) {
    if(function.isDeclaration())continue;
    unsigned observations=0,chains=0,locals=0;
    for(Instruction &instruction:instructions(function)) {
      if(auto *store=dyn_cast<StoreInst>(&instruction);store && store->getValueOperand()->getType()->isIntegerTy())
        observations+=ebpfos::scalarAddressObservationStore(*store,*store->getValueOperand(),store->getOperandUse(0));
      if(auto *load=dyn_cast<LoadInst>(&instruction);load && load->getType()->isPointerTy()) {
        SmallVector<LoadInst*,8> reads;
        chains+=ebpfos::chainReads(*load,function,reads);
        if(isa<AllocaInst>(getUnderlyingObject(load->getPointerOperand())))locals+=sources.loadedPointer(*load)!=nullptr;
      }
    }
    outs()<<function.getName()<<'\t'<<observations<<'\t'<<chains<<'\t'<<locals<<'\n';
  }
  return verifyModule(*module,&errs())?4:0;
}
