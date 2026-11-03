// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf/btf_object_layout.h"
#include "../idioms/checked_address_identity.h"
#include "../native_set/pointer_argument_layout.h"
#include <llvm/ADT/SmallPtrSet.h>
#include <llvm/ADT/STLFunctionalExtras.h>
#include <llvm/IR/IntrinsicInst.h>

namespace ebpfos::component_link {
// A copied pointer embeds no pointee offsets. Inspect its complete use graph:
// only full-word stores, equality, representation-preserving copies and
// independently checked forwarding calls qualify. The ordinary verifier still
// checks every destination, stored value and callee argument contract.
inline bool pointerTransportOnly(const llvm::Value &value,
    llvm::function_ref<bool(const llvm::CallBase &,unsigned)> acceptsCall={},
    bool addressWord=false) {
 using namespace llvm;
 auto ordinary=[](Type *type) {
  return type->isPointerTy() && !type->getPointerAddressSpace();
 };
 auto representation=[&](Type *type) {
  return ordinary(type) || type->isIntegerTy(64);
 };
 if(!ordinary(value.getType()) && !(addressWord && value.getType()->isIntegerTy(64)))return false;
 SmallVector<const Value *,8> pending{&value};SmallPtrSet<const Value *,16> seen;
 while(!pending.empty()) {
  auto *next=pending.pop_back_val();if(!seen.insert(next).second)continue;
  for(const Use &use:next->uses()) {
   auto *user=use.getUser();
   if(isa<DbgInfoIntrinsic>(user))continue;
   if(auto *call=dyn_cast<CallBase>(user)) {
    if(ebpfos::addressDependencyInput(const_cast<CallBase *>(call))==next) {
     pending.push_back(call);continue;
    }
    if(!ordinary(next->getType()) || !acceptsCall || !call->isArgOperand(&use) ||
        !acceptsCall(*call,call->getArgOperandNo(&use)))return false;
    continue;
   }
   if(auto *store=dyn_cast<StoreInst>(user)) {
    if(store->getValueOperand()!=next || store->getPointerOperand()==next)return false;
    continue;
   }
   if(auto *compare=dyn_cast<ICmpInst>(user);compare && compare->isEquality())continue;
   // A source ptrtoint/spill copies exactly the same native register word
   // as a pointer-valued spill. It embeds no pointee offsets. Keep the cast
   // and store: the verifier still sees and checks the original pointer.
   if(!(isa<BitCastInst>(user)||isa<PtrToIntInst>(user)||isa<IntToPtrInst>(user)||
        isa<PHINode>(user)||isa<SelectInst>(user)||isa<FreezeInst>(user)) ||
       !representation(user->getType()))return false;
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
 // A forward declaration carries the same nominal pointer through a checked
 // native call without embedding any pointee offsets. Revalidate the actual
 // image prototype; the verifier still checks that call's type, NULL, trust,
 // lifetime and size requirements. Neither this audit nor the tied-register
 // address dependency grants a capability or changes executable code.
 auto forwards=[&](const llvm::CallBase &call,unsigned index) {
  return ebpfos::native_set::checkedNativePointerArgument(types,id,call,index);
 };
 bool word=argument.getType()->isIntegerTy(64) && argument.getParent()->getAttributes().
     hasParamAttr(argument.getArgNo(),"ebpfos.address.word");
 return types.layout.getPointerSizeInBits(0)==64 &&
     !types.layout.isNonIntegralAddressSpace(0) &&
     objectParameterLayout(types,id,source,true) &&
     pointerTransportOnly(argument,forwards,word);
}
}
