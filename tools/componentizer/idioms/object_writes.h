// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "image_nonnull_arguments.h"
#include "../btf_image.h"
#include "../plan/asm_call_metadata.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/IntrinsicInst.h"

namespace ebpfos {
// Source proof attributes are retained independently of LLVM's optimization
// promises. Their emitted contracts still check every remaining BPF caller.
inline bool provenNonnullObjectInput(const llvm::Argument &argument) {
  auto attributes=argument.getParent()->getAttributes();
  return checkedNonnullArgument(argument) ||
      attributes.hasParamAttr(argument.getArgNo(),ClosedImageNonnullAttribute) ||
      attributes.hasParamAttr(argument.getArgNo(),InferredNonnullAttribute);
}
inline bool writesThroughObject(llvm::Argument &argument,const BTF &image) {
  using namespace llvm;
  SmallVector<Value *,16> pending{&argument};SmallPtrSet<Value *,32> seen;
  while(!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(User *user:value->users()) {
      if(auto *store=dyn_cast<StoreInst>(user)) {
        if(store->getPointerOperand()==value)return true;
      } else if(auto *exchange=dyn_cast<AtomicCmpXchgInst>(user)) {
        if(exchange->getPointerOperand()==value)return true;
      } else if(auto *update=dyn_cast<AtomicRMWInst>(user)) {
        if(update->getPointerOperand()==value)return true;
      } else if(auto *memory=dyn_cast<MemIntrinsic>(user)) {
        if(memory->getRawDest()==value)return true;
      } else if(auto *call=dyn_cast<CallBase>(user)) {
        if(isa<CallBrInst>(call)) {
          for(Use &use:call->args()) {
            if(use.get()!=value)continue;
            auto access=protectedStoreMemoryAccess(*call,use);
            if(access && access->writes)return true;
          }
          continue;
        }
      } else if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        if(gep->getPointerOperand()==value && !gep->getPointerAddressSpace())pending.push_back(gep);
      } else if(auto *load=dyn_cast<LoadInst>(user)) {
        if(load->getPointerOperand()==value && load->getType()->isPointerTy() &&
            !load->getType()->getPointerAddressSpace())pending.push_back(load);
      } else if(auto *step=dyn_cast<Instruction>(user)) {
        if(step->getType()->isPointerTy() && !step->getType()->getPointerAddressSpace() &&
            (isa<BitCastInst>(step) || isa<FreezeInst>(step) ||
             isa<PHINode>(step) || isa<SelectInst>(step)))pending.push_back(step);
      }
    }
  }
  return false;
}
}
