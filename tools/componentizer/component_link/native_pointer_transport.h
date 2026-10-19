// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_object_layout.h"
#include "../idioms/checked_address_identity.h"
#include "../native_set/call_witness.h"
#include <llvm/ADT/SmallPtrSet.h>
#include <llvm/ADT/STLFunctionalExtras.h>
#include <llvm/IR/IntrinsicInst.h>

namespace ebpfos::component_link {
// A copied pointer embeds no pointee offsets. Inspect its complete use graph:
// only pointer-value stores, equality, representation-preserving copies and
// independently checked forwarding calls qualify. The ordinary verifier still
// checks every destination, stored value and callee argument contract.
inline bool pointerTransportOnly(const llvm::Value &value,
    llvm::function_ref<bool(const llvm::CallBase &,unsigned)> acceptsCall={}) {
 using namespace llvm;
 auto ordinary=[](Type *type) {
  return type->isPointerTy() && !type->getPointerAddressSpace();
 };
 if(!ordinary(value.getType()))return false;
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
    if(!acceptsCall || !call->isArgOperand(&use) ||
        !acceptsCall(*call,call->getArgOperandNo(&use)))return false;
    continue;
   }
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
 // A forward declaration carries the same nominal pointer through a checked
 // native call without embedding any pointee offsets. Revalidate the actual
 // image prototype; the verifier still checks that call's type, NULL, trust,
 // lifetime and size requirements. Neither this audit nor the tied-register
 // address dependency grants a capability or changes executable code.
 auto forwards=[&](const llvm::CallBase &call,unsigned index) {
  using namespace llvm;
  auto *record=ebpfos::native_set::checkedNativeCall(call);
  if(!record)return false;
  auto name=cast<MDString>(record->getOperand(1))->getString();
  auto functions=types.image.find(BTF_KIND_FUNC,name);
  unsigned function=mdconst::extract<ConstantInt>(record->getOperand(2))->getZExtValue();
  unsigned prototype=mdconst::extract<ConstantInt>(record->getOperand(3))->getZExtValue();
  if(functions.size()!=1 || functions[0]!=function ||
      types.image.type(function)->type!=prototype)return false;
  auto *native=types.image.type(prototype);
  if(!native || !btf_is_func_proto(native) || btf_vlen(native)!=call.arg_size() ||
      index>=btf_vlen(native) ||
      !types.equivalent(id,btf_params(native)[index].type))return false;
  for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,
      Attribute::InAlloca,Attribute::Preallocated})
   if(call.paramHasAttr(index,kind) ||
       call.getCalledFunction()->hasParamAttribute(index,kind))return false;
  return true;
 };
 return objectParameterLayout(types,id,source,true) &&
     pointerTransportOnly(argument,forwards);
}
}
