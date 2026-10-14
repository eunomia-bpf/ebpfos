// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "read_globals.h"

namespace ebpfos::native_set {
// Only the containing allocation is observed. Reuse the complete scalar/
// pointer-cell layout comparison; pointee graphs are not accessed or called.
// Nested aggregates and bitfields remain outside this address-only rule.
inline bool identityStorageDescription(ebpfos::ImageTypes &types,unsigned id,
    llvm::DIType *source) {
  auto *record=types.image.type(types.image.strip(id));
  if(!record || !btf_is_struct(record) || !btf_vlen(record))return false;
  for(unsigned i=0;i<btf_vlen(record);++i) {
    auto field=btf_members(record)[i];
    auto *leaf=types.image.type(types.image.strip(field.type));
    int64_t bytes=btf__resolve_size(types.image.data,field.type);
    unsigned bits=btf_member_bit_offset(record,i);
    if(!leaf || btf_member_bitfield_size(record,i) || bits%8 || bytes<=0 || bytes>8 ||
       (!btf_is_ptr(leaf) && !btf_is_int(leaf) && !btf_is_enum(leaf) && !btf_is_enum64(leaf)) ||
       !scalarReadRegion(types,id,source,bits/8,bytes*8,btf_is_ptr(leaf)))return false;
  }
  return true;
}
// An address comparison observes the original allocation, not a copied ops
// table. Import that VAR without materializing its native code addresses.
// Field accesses, escaping addresses and ordered comparisons need separate
// interfaces. This gives no callable target, memory access or write authority.
template<class StorageMatches>
unsigned importNativeGlobalIdentities(llvm::Module &module,
    ebpfos::ImageTypes &types,StorageMatches storageMatches) {
  using namespace llvm;
  auto allocated=persistentGlobalVariables(types);unsigned count=0;
  for(GlobalVariable &global:module.globals()) {
    if(!global.hasDefinitiveInitializer() || !global.hasExternalLinkage() ||
       global.isExternallyInitialized() || global.isThreadLocal() ||
       global.getAddressSpace() || global.getSection()==".ksyms" ||
       global.getSection().contains("percpu") || global.use_empty())continue;
    SmallVector<Constant *,16> pending{global.getInitializer()};
    SmallPtrSet<Constant *,32> seen;bool native=false;
    while(!pending.empty()) {
      auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
      if(auto *function=dyn_cast<Function>(value)) {
        native |= function->isDeclaration() && function->getSection()==".ksyms" &&
                  bool(function->getMetadata("ebpfos.native.entry"));
      } else if(!isa<GlobalValue>(value))
        for(Value *operand:value->operands())if(auto *next=dyn_cast<Constant>(operand))
          pending.push_back(next);
    }
    if(!native)continue;
    bool complete=true;unsigned comparisons=0;
    for(User *user:global.users()) {
      if(isa<DbgInfoIntrinsic>(user))continue;
      auto *compare=dyn_cast<ICmpInst>(user);
      if(!compare || !compare->isEquality() ||
         !compare->getOperand(0)->getType()->isPointerTy() ||
         compare->getOperand(0)->getType()->getPointerAddressSpace()) {
        complete=false;break;
      }
      ++comparisons;
    }
    if(!complete || !comparisons)continue;
    auto ids=types.image.find(BTF_KIND_VAR,global.getName());
    if(ids.size()!=1)continue;
    auto *variable=types.image.type(ids[0]);
    if(!allocated.count(variable) || btf_var(variable)->linkage!=BTF_VAR_GLOBAL_ALLOCATED ||
       types.declarationTags.count(ids[0]) ||
       !storageMatches(global.getValueType(),variable->type))continue;
    SmallVector<DIGlobalVariableExpression *,2> descriptions;
    ebpfos::sourceGlobalDebug(global,descriptions);complete=!descriptions.empty();
    for(auto *expression:descriptions)
      complete &= expression->getExpression()->getNumElements()==0 &&
                  identityStorageDescription(types,variable->type,expression->getVariable()->getType());
    if(!complete)continue;
    // Preserve the source initializer as metadata evidence, never emitted
    // data. Comparisons keep their actual operands and predicates.
    global.setMetadata("ebpfos.native.global.identity",MDNode::get(module.getContext(),{
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),ids[0])),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),variable->type)),
      ConstantAsMetadata::get(global.getInitializer())}));
    global.setInitializer(nullptr);global.setSection(".ksyms");
    global.setDSOLocal(false);global.setVisibility(GlobalValue::DefaultVisibility);++count;
  }
  return count;
}
} // namespace ebpfos::native_set
