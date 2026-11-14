// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "image_nonnull_arguments.h"
#include "../btf_image.h"
#include "../plan/koperation_result.h"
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
            auto access=koperationMemoryAccess(*call,use);
            if(access && access->writes)return true;
          }
          continue;
        }
        auto *instruction=dyn_cast<CallInst>(call);
        unsigned id=instruction ? koperationFunction(*instruction):0;
        auto *native=id ? image.type(id):nullptr;
        auto *proto=native && btf_is_func(native) ? image.type(native->type):nullptr;
        if(!proto || !btf_is_func_proto(proto) ||
            btf_vlen(proto)!=call->arg_size())continue;
        for(Use &use:call->args()) {
          if(use.get()!=value)continue;
          auto *parameter=image.type(image.strip(btf_params(proto)[call->getArgOperandNo(&use)].type));
          auto access=koperationMemoryAccess(*call,use);
          // Reuse the decoded instruction's existing write description. This
          // imposes an input requirement only; it grants no field authority,
          // selected CPU instance, stored-value fact or lifetime to a load.
          if(parameter && btf_is_ptr(parameter) && access && access->writes)return true;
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
