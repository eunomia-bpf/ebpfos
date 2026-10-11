// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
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
// Preserve null exclusion through constant memory offsets and joins. A BTF
// argument extent is a minimum requirement, not the maximum allocation size:
// a static helper may receive a larger caller-owned buffer. The stock verifier
// checks these pointer calculations and the complete callee range, including
// whether an offset leaves the actual object. Do not derive LLVM attributes
// or bounds for scalar call results from this null-exclusion proof.
inline bool nonnullMemoryMember(llvm::Value *value,const llvm::Function &caller) {
  using namespace llvm;
  const auto &layout=caller.getParent()->getDataLayout();
  SmallPtrSet<Value *,16> active;
  auto known=[&](auto &&self,Value *value,APInt offset)->bool {
    if(!active.insert(value).second)return false;
    struct Pop {SmallPtrSetImpl<Value *> &active;Value *value;
      ~Pop(){active.erase(value);} } pop{active,value};
    if(auto *gep=dyn_cast<GEPOperator>(value)) {
      if(gep->getPointerAddressSpace() ||
          !gep->accumulateConstantOffset(layout,offset))return false;
      return self(self,gep->getPointerOperand(),offset);
    }
    if(auto *cast=dyn_cast<BitCastOperator>(value)) {
      if(!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace() ||
          !cast->getOperand(0)->getType()->isPointerTy() ||
          cast->getOperand(0)->getType()->getPointerAddressSpace())return false;
      return self(self,cast->getOperand(0),offset);
    }
    if(auto *phi=dyn_cast<PHINode>(value))
      return phi->getNumIncomingValues() && llvm::all_of(phi->incoming_values(),
          [&](Value *incoming){return self(self,incoming,offset);});
    if(auto *select=dyn_cast<SelectInst>(value))
      return self(self,select->getTrueValue(),offset) &&
          self(self,select->getFalseValue(),offset);
    auto *argument=dyn_cast<Argument>(value);
    return argument && argument->getParent()==&caller && nonnullMemoryArgument(*argument) &&
        offset.isSignedIntN(64) && !offset.isNegative();
  };
  return known(known,value,APInt(layout.getIndexSizeInBits(0),0));
}
// Reject an explicitly invalid NULL call early. Other source values retain
// their existing BTF argument contract and original instructions: L1 checks
// both literal NULL and nullable pointer states at the actual global call,
// together with bounds, writable storage and initialization. Failure of the
// LLVM nonzero analysis is not evidence that this verifier obligation fails.
inline unsigned checkMemoryCallContracts(llvm::Module &module) {
  using namespace llvm;
  unsigned checked=0;
  for(Function &caller:module) {
    if(caller.isDeclaration())continue;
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
        if(isa<ConstantPointerNull>(value->stripPointerCasts())) {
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
