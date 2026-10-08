// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Dominators.h"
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
// Preserve the emitted object's required contract at an in-bounds constant
// member address. This is not an optimizer nonnull inference: the stock
// verifier must establish the complete incoming object and the callee range.
inline bool nonnullMemoryMember(llvm::Value *value,const llvm::Function &caller) {
  using namespace llvm;
  const auto &layout=caller.getParent()->getDataLayout();
  APInt offset(layout.getIndexSizeInBits(0),0);
  while(true) {
    if(auto *gep=dyn_cast<GEPOperator>(value)) {
      if(!gep->isInBounds() || gep->getPointerAddressSpace() ||
          !gep->accumulateConstantOffset(layout,offset))return false;
      value=gep->getPointerOperand();continue;
    }
    if(auto *cast=dyn_cast<BitCastOperator>(value)) {
      if(!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace() ||
          !cast->getOperand(0)->getType()->isPointerTy() ||
          cast->getOperand(0)->getType()->getPointerAddressSpace())return false;
      value=cast->getOperand(0);continue;
    }
    break;
  }
  auto *argument=dyn_cast<Argument>(value);
  if(!argument || argument->getParent()!=&caller || !nonnullMemoryArgument(*argument) ||
      !offset.isSignedIntN(64) || offset.isNegative())return false;
  if(offset.isZero())return true;
  auto *scope=caller.getSubprogram();
  if(!scope->getType())return false;
  auto signature=scope->getType()->getTypeArray();
  if(signature.size()!=caller.arg_size()+1)return false;
  auto strip=[](DIType *type) {
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      unsigned tag=derived->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      type=derived->getBaseType();
    }
    return type;
  };
  auto *pointer=dyn_cast_or_null<DIDerivedType>(strip(dyn_cast_or_null<DIType>(
      signature[argument->getArgNo()+1])));
  auto *pointee=pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
      pointer->getSizeInBits()==layout.getPointerSizeInBits(0) ? strip(pointer->getBaseType()) : nullptr;
  uint64_t bits=pointee ? pointee->getSizeInBits() : 0;
  return bits && !(bits%8) && offset.getZExtValue()<bits/8;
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
        if(!known)known=nonnullMemoryMember(value,caller);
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
