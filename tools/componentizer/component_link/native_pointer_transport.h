// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_object_layout.h"
#include <llvm/ADT/SmallPtrSet.h>
#include <llvm/IR/IntrinsicInst.h>

namespace ebpfos::component_link {
// A copied pointer embeds no pointee offsets. Inspect its complete use graph:
// only pointer-value stores, equality and representation-preserving copies
// qualify. The ordinary verifier still checks every destination and stored
// value, and the cold binder still checks all argument contracts.
inline bool pointerTransportOnly(const llvm::Value &value) {
 using namespace llvm;
 auto ordinary=[](Type *type) {
  return type->isPointerTy() && !type->getPointerAddressSpace();
 };
 if(!ordinary(value.getType()))return false;
 SmallVector<const Value *,8> pending{&value};SmallPtrSet<const Value *,16> seen;
 while(!pending.empty()) {
  auto *next=pending.pop_back_val();if(!seen.insert(next).second)continue;
  for(auto *user:next->users()) {
   if(isa<DbgInfoIntrinsic>(user))continue;
   if(auto *store=dyn_cast<StoreInst>(user)) {
    if(store->getValueOperand()!=next || store->getPointerOperand()==next)return false;
    continue;
   }
   if(auto *compare=dyn_cast<ICmpInst>(user);compare && compare->isEquality())continue;
   if(!(isa<BitCastInst>(user)||isa<PHINode>(user)||isa<SelectInst>(user)||
        isa<FreezeInst>(user)) || !ordinary(user->getType()))return false;
   pending.push_back(user);
  }
 }
 return true;
}
inline bool nativePointerTransportLayout(ImageTypes &types,unsigned id,
                                         llvm::DIType *source,
                                         const llvm::Argument &argument) {
 auto *pointer=types.image.type(types.image.strip(id));
 auto *record=pointer && btf_is_ptr(pointer)?
     types.image.type(types.image.strip(pointer->type)):nullptr;
 if(!record || !(btf_is_struct(record)||btf_is_union(record)||btf_is_fwd(record)) ||
     types.image.name(types.image.strip(pointer->type)).empty() ||
     argument.hasByValAttr() || argument.hasStructRetAttr() ||
     argument.hasAttribute(llvm::Attribute::ByRef) || argument.hasInAllocaAttr() ||
     argument.hasAttribute(llvm::Attribute::Preallocated))return false;
 return pointerTransportOnly(argument) &&
     objectParameterLayout(types,id,source,true);
}
}
