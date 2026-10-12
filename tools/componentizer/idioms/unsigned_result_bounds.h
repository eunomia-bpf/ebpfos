// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "unsigned_remaining_count.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/TargetLibraryInfo.h"

namespace ebpfos {
// A compiler fact about all returns of the translated body. Extraction retains
// it on that exact callee declaration. It is not a verifier range annotation.
inline void describeUnsignedResultBounds(llvm::Function &function) {
  using namespace llvm;
  for (Argument &argument:function.args())
    function.removeParamAttr(argument.getArgNo(),"ebpfos.result.unsigned-bound");
  if (function.isDeclaration() || !function.getReturnType()->isIntegerTy(64))return;
  DominatorTree dominators(function);LoopInfo loops(dominators);
  AssumptionCache assumptions(function);
  TargetLibraryInfoImpl implementation(Triple(function.getParent()->getTargetTriple()));
  TargetLibraryInfo library(implementation);
  ScalarEvolution evolution(function,library,assumptions,dominators,loops);
  LazyValueInfo ranges(&assumptions,&function.getParent()->getDataLayout());
  std::string indices;
  for (Argument &argument:function.args()) {
    if (!argument.getType()->isIntegerTy(64))continue;
    UnsignedRemainingCountProof proof(function,argument,ranges,evolution,dominators);
    if (!proof.holds())continue;
    function.addParamAttr(argument.getArgNo(),
        Attribute::get(function.getContext(),"ebpfos.result.unsigned-bound"));
    if (!indices.empty())indices+=',';
    indices+=std::to_string(argument.getArgNo());
  }
  if (!indices.empty()) {
    errs()<<"UNSIGNED_RESULT_BOUND "<<function.getName()<<" inputs="<<indices<<'\n';
  }
}
// Follow only the actual compiled callee and its unchanged count operand.
inline llvm::Value *unsignedResultInput(llvm::CallBase &call,llvm::Value *size) {
  using namespace llvm;
  if (call.hasOperandBundles() || !call.getType()->isIntegerTy(64))return nullptr;
  Function *callee=protectedCallTarget(call);
  unsigned displacement=callee?1:0;
  if (!callee)callee=call.getCalledFunction();
  if (!callee || call.arg_size()!=callee->arg_size()+displacement ||
      call.getType()!=callee->getReturnType())return nullptr;
  for (Argument &argument:callee->args()) {
    unsigned index=argument.getArgNo();
    if (!callee->getAttributes().hasParamAttr(index,"ebpfos.result.unsigned-bound"))continue;
    if (!argument.getType()->isIntegerTy(64))return nullptr;
    if (call.getArgOperand(index+displacement)==size)return size;
  }
  return nullptr;
}
} // namespace ebpfos
