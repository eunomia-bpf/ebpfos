// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/ErrorHandling.h"

namespace component_link {
inline bool nonnullMemoryArgument(const llvm::Argument &argument) {
  using namespace llvm;
  auto *scope=argument.getParent()->getSubprogram();
  if(!scope || !argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace())return false;
  for(Metadata *node:scope->getRetainedNodes()) {
    auto *variable=dyn_cast_or_null<DILocalVariable>(node);
    if(!variable || variable->getArg()!=argument.getArgNo()+1)continue;
    auto *annotations=dyn_cast_or_null<MDNode>(variable->getRawAnnotations());
    if(!annotations)continue;
    for(const MDOperand &node:annotations->operands()) {
      auto *tag=dyn_cast_or_null<MDNode>(node.get());
      if(!tag || tag->getNumOperands()!=2)continue;
      auto *kind=dyn_cast_or_null<MDString>(tag->getOperand(0));
      auto *value=dyn_cast_or_null<MDString>(tag->getOperand(1));
      if(kind && value && kind->getString()=="btf_decl_tag" && value->getString()=="arg:nonnull")return true;
    }
  }
  return false;
}
// The pinned upstream check_mem_reg accepts literal NULL before checking a
// nonnull global-memory argument. Do not rely on that hole. Enforce the emitted
// ABI's null exclusion statically in LLVM, with no new runtime instructions or
// optimizer attributes. The stock verifier still checks memory bounds, writable
// storage and initialization. A caller's identical ABI is an entry precondition;
// every compiled incoming call must establish it in turn.
inline unsigned checkMemoryCallContracts(llvm::Module &module) {
  using namespace llvm;
  unsigned checked=0;
  for(Function &caller:module) {
    if(caller.isDeclaration())continue;
    DominatorTree dominators(caller);
    for(Instruction &instruction:instructions(caller)) {
      auto *call=dyn_cast<CallBase>(&instruction);
      if(!call || call->isInlineAsm())continue;
      auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
      if(!callee || callee->isIntrinsic())continue;
      for(Argument &formal:callee->args()) {
        if(!nonnullMemoryArgument(formal))continue;
        unsigned index=formal.getArgNo();
        if(index>=call->arg_size())report_fatal_error("nonnull memory ABI: missing call argument");
        Value *value=call->getArgOperand(index);
        bool known=isKnownNonZero(value,module.getDataLayout(),0,nullptr,call,&dominators);
        if(!known)
          if(auto *argument=dyn_cast<Argument>(value->stripPointerCasts()))
            known=argument->getParent()==&caller && nonnullMemoryArgument(*argument);
        if(!known) {
          errs()<<"NONNULL_MEMORY_CALL caller="<<caller.getName()<<" callee="<<callee->getName()
                <<" argument="<<index<<" value="<<*value<<'\n';
          report_fatal_error("nonnull memory ABI: caller must statically prove a non-null object");
        }
        ++checked;
      }
    }
  }
  return checked;
}
} // namespace component_link
