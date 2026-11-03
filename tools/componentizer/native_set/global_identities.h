// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "read_globals.h"
#include "static_data_identity.h"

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
// Import an original allocation through a checked observation interface.
// Equality observes only identity; fixed scalar/NULL-presence reads observe
// only their checked source/BTF regions. Neither imports callable values or
// grants write authority. Keep escaping addresses and other field uses open.
template<class StorageMatches>
unsigned importNativeGlobalObservations(llvm::Module &module,
    ebpfos::ImageTypes &types,StorageMatches storageMatches,
    const char *imagePath,bool scalarReads,
    llvm::SmallPtrSetImpl<llvm::Function *> *discharged=nullptr) {
  using namespace llvm;
  auto allocated=persistentGlobalVariables(types);unsigned count=0;
  for(GlobalVariable &global:module.globals()) {
    if(!global.hasDefinitiveInitializer() || !global.hasExternalLinkage() ||
       global.isExternallyInitialized() || global.isThreadLocal() ||
       global.getAddressSpace() || global.getSection()==".ksyms" ||
       global.getSection().contains("percpu") || global.use_empty())continue;
    SmallVector<Constant *,16> pending{global.getInitializer()};
    SmallPtrSet<Constant *,32> seen;bool native=false;
    SmallPtrSet<Function *,16> initializerFunctions;
    while(!pending.empty()) {
      auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
      if(auto *function=dyn_cast<Function>(value)) {
        initializerFunctions.insert(function);
        native |= function->isDeclaration() && function->getSection()==".ksyms" &&
                  bool(function->getMetadata("ebpfos.native.entry"));
      } else if(!isa<GlobalValue>(value))
        for(Value *operand:value->operands())if(auto *next=dyn_cast<Constant>(operand))
          pending.push_back(next);
    }
    // Equality observes this allocation, not its stored callbacks. Their
    // call ABI (including packet adapters) is not an identity requirement.
    // Scalar/presence reads retain their existing native-import restriction.
    if(scalarReads && !native)continue;
    SmallVector<GlobalScalarRead,8> reads;
    bool complete=true;unsigned comparisons=0;
    if(scalarReads)complete=globalScalarReadUses(global,reads);
    else for(User *user:global.users()) {
      if(isa<DbgInfoIntrinsic>(user))continue;
      auto *compare=dyn_cast<ICmpInst>(user);
      if(!compare || !compare->isEquality() ||
         !compare->getOperand(0)->getType()->isPointerTy() ||
         compare->getOperand(0)->getType()->getPointerAddressSpace()) {
        complete=false;break;
      }
      ++comparisons;
    }
    if(!complete || (!scalarReads && !comparisons))continue;
    auto ids=types.image.storageVariables(global.getName());
    if(ids.size()!=1)continue;
    auto *variable=types.image.type(ids[0]);
    bool local=btf_var(variable)->linkage==BTF_VAR_STATIC;
    if(!allocated.count(variable) ||
       (!local && btf_var(variable)->linkage!=BTF_VAR_GLOBAL_ALLOCATED) ||
       types.declarationTags.count(ids[0]) ||
       !storageMatches(global.getValueType(),variable->type))continue;
    auto extent=btf__resolve_size(types.image.data,variable->type);
    if(local && (extent<=0 || !types.storageIdentities(imagePath).contains(global.getName(),extent)))continue;
    SmallVector<DIGlobalVariableExpression *,2> descriptions;
    ebpfos::sourceGlobalDebug(global,descriptions);complete=!descriptions.empty();
    for(auto *expression:descriptions)
      complete &= expression->getExpression()->getNumElements()==0 &&
                  (!local || expression->getVariable()->isLocalToUnit()) &&
                  (scalarReads ? scalarReadDescription(types,variable->type,
                      expression->getVariable()->getType(),reads) :
                   identityStorageDescription(types,variable->type,expression->getVariable()->getType()));
    if(!complete)continue;
    // Preserve the source initializer as metadata evidence, never emitted
    // data. All executable operands and operations stay unchanged.
    global.setMetadata(scalarReads ? "ebpfos.native.global.scalar.read" :
        "ebpfos.native.global.identity",MDNode::get(module.getContext(),{
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),ids[0])),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),variable->type)),
      ConstantAsMetadata::get(global.getInitializer())}));
    global.setInitializer(nullptr);global.setSection(".ksyms");
    if(discharged)discharged->insert(initializerFunctions.begin(),initializerFunctions.end());
    global.setDSOLocal(false);global.setVisibility(GlobalValue::DefaultVisibility);++count;
  }
  return count;
}
template<class StorageMatches>
unsigned importNativeGlobalIdentities(llvm::Module &module,
    ebpfos::ImageTypes &types,StorageMatches storageMatches,
    const char *imagePath=nullptr,
    llvm::SmallPtrSetImpl<llvm::Function *> *discharged=nullptr) {
  return importNativeGlobalObservations(module,types,storageMatches,imagePath,false,discharged);
}
template<class StorageMatches>
unsigned importNativeGlobalScalarReads(llvm::Module &module,
    ebpfos::ImageTypes &types,StorageMatches storageMatches,
    const char *imagePath=nullptr) {
  return importNativeGlobalObservations(module,types,storageMatches,imagePath,true);
}
} // namespace ebpfos::native_set
