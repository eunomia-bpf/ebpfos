// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "scalar_shift_counts.h"
#include "llvm/IR/InstIterator.h"

namespace ebpfos {
// A global scalar return loses its range at the BPF call boundary. Expose
// ordinary, finite arithmetic at address consumers after all ABI lowering.
// Keep the callee's linkage and independent entry check unchanged.
inline bool finiteScalarBody(const llvm::Function &function) {
  using namespace llvm;
  auto scalar=[](Type *type) {
    return type->isIntegerTy() && type->getIntegerBitWidth()<=64;
  };
  auto *scope=function.getSubprogram();
  if(!scope || !(scope->getFlags() & DINode::FlagArtificial))return false;
  if(!function.hasExactDefinition() || function.isVarArg() ||
      function.size()!=1 || !scalar(function.getReturnType()))return false;
  for(const Argument &argument:function.args())
    if(!scalar(argument.getType()))return false;
  unsigned operations=0;
  for(const Instruction &instruction:instructions(function)) {
    if(isa<DbgInfoIntrinsic>(instruction))continue;
    // Limit inline growth only; every skipped call retains its original body.
    if(++operations>128 || (!isa<ReturnInst>(instruction) &&
        !isa<BinaryOperator>(instruction) && !isa<CastInst>(instruction) &&
        !isa<SelectInst>(instruction) && !isa<ICmpInst>(instruction)))return false;
    if(!isa<ReturnInst>(instruction) && !scalar(instruction.getType()))return false;
    for(const Value *operand:instruction.operands())
      if(!scalar(operand->getType()) ||
          (isa<Constant>(operand) && !isa<ConstantInt>(operand)))return false;
  }
  return true;
}
inline unsigned inlineAddressScalarCalls(llvm::Module &module) {
  using namespace llvm;
  SmallVector<CallInst *,16> calls;
  for(Function &function:module)
    for(Instruction &instruction:instructions(function))
      if(auto *call=dyn_cast<CallInst>(&instruction))
        if(auto *callee=call->getCalledFunction())
          if(!call->isMustTailCall() && !call->hasOperandBundles() &&
              finiteScalarBody(*callee) && scalarNeedsCallerContext(call))
            calls.push_back(call);
  unsigned count=0;
  for(CallInst *call:calls) {
    InlineFunctionInfo info;
    if(InlineFunction(*call,info).isSuccess())++count;
  }
  return count;
}
}
