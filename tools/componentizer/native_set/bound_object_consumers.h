// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "global_object_uses.h"
#include "../idioms/percpu_area_types.h"
#include "llvm/ADT/DenseMap.h"

namespace ebpfos::native_set {
// Check every actual address in an acyclic source selection. The leaf proof
// still establishes the allocation, exact member, qualifiers and lifetime;
// a selection itself supplies none of those facts. Keep the original value
// and its condition/edges, and never re-read a pointer or select a CPU here.
// Cycles, variable offsets, NULL and loaded pointers stay with their ordinary
// consumers unless the leaf proof can independently establish them.
template<class LeafProof>
inline bool allStorageAlternatives(llvm::Value *value,const llvm::DataLayout &layout,
                                   LeafProof leaf) {
  using namespace llvm;
  if(layout.getPointerSizeInBits(0)!=64 || layout.getIndexSizeInBits(0)!=64 ||
      layout.isNonIntegralAddressSpace(0))return false;
  DenseMap<std::pair<Value *,int64_t>,bool> checked;
  SmallPtrSet<Value *,16> active;
  auto visit=[&](auto &&self,Value *value,int64_t offset)->bool {
    if(!value || !value->getType()->isPointerTy() ||
        value->getType()->getPointerAddressSpace())return false;
    auto key=std::pair{value,offset};
    if(auto found=checked.find(key);found!=checked.end())return found->second;
    if(!active.insert(value).second)return false;
    bool valid=false;
    if(auto *gep=dyn_cast<GEPOperator>(value)) {
      APInt delta(64,0);int64_t combined=0;
      if(gep->accumulateConstantOffset(layout,delta) &&
          !__builtin_add_overflow(offset,delta.getSExtValue(),&combined))
        valid=self(self,gep->getPointerOperand(),combined);
    } else if(auto *choice=dyn_cast<SelectInst>(value)) {
      valid=self(self,choice->getTrueValue(),offset) &&
          self(self,choice->getFalseValue(),offset);
    } else if(auto *phi=dyn_cast<PHINode>(value)) {
      valid=phi->getNumIncomingValues()!=0;
      for(Value *incoming:phi->incoming_values())
        valid &= self(self,incoming,offset);
    } else valid=leaf(value,offset);
    active.erase(value);checked[key]=valid;return valid;
  };
  return visit(visit,value,0);
}
// This names a permanent native allocation, never a loaded pointer. The
// global-call contract checks the actual address/member at every call; the
// native consumer is independently checked inside the existing forwarder.
inline unsigned boundNativeAllocation(llvm::GlobalVariable &global,ImageTypes &types,
    const llvm::SmallPtrSetImpl<const btf_type *> &allocated,
    const StaticDataIdentities &identities,bool cpu=false) {
  using namespace llvm;
  if(!global.isDeclaration() || global.getSection()!=".ksyms" ||
      !global.hasExternalLinkage() || global.isConstant() || global.isThreadLocal() ||
      global.getAddressSpace() || global.isExternallyInitialized())return 0;
  auto vars=types.image.find(BTF_KIND_VAR,global.getName());if(vars.size()!=1)return 0;
  unsigned id=vars[0];auto *var=types.image.type(id);
  bool local=btf_var(var)->linkage==BTF_VAR_STATIC;
  if((!local && btf_var(var)->linkage!=BTF_VAR_GLOBAL_ALLOCATED) ||
      types.declarationTags.count(id))return 0;
  unsigned root=var->type;
  while(root && btf_is_typedef(types.image.type(root)))root=types.image.type(root)->type;
  auto *record=types.image.type(root);auto bytes=btf__resolve_size(types.image.data,root);
  if(!record || !btf_is_struct(record) || bytes<=0)return 0;
  if(cpu) {
    // The existing whole-area declaration is intentionally opaque in LLVM.
    // Its native BTF allocation and matching binding coordinates define its
    // extent; no private LLVM allocation or invented member layout is used.
    auto area=ebpfos::cpuAreaView(types.image);
    auto *symbol=global.getMetadata("ebpfos.percpu.symbol");
    auto *extent=global.getMetadata("ebpfos.percpu.area.root");
    auto number=[](MDNode *node,unsigned count,unsigned index)->ConstantInt * {
      return node && node->getNumOperands()==count ?
          mdconst::dyn_extract<ConstantInt>(node->getOperand(index)):nullptr;
    };
    auto *variable=number(symbol,2,0),*type=number(symbol,2,1),*size=number(extent,1,0);
    if(!area || area->variable!=id || area->type!=root || !variable || !type || !size ||
        !variable->getType()->isIntegerTy(32) || !type->getType()->isIntegerTy(32) ||
        !size->getType()->isIntegerTy(32) || variable->getZExtValue()!=id ||
        type->getZExtValue()!=root || size->getZExtValue()!=area->size)return 0;
    return root;
  }
  if(!allocated.count(var) || !global.getValueType()->isSized())return 0;
  auto extent=types.layout.getTypeAllocSize(global.getValueType());
  if(extent.isScalable() || extent.getFixedValue()!=uint64_t(bytes) ||
      (local && !identities.contains(global.getName(),bytes)))return 0;
  SmallVector<DIGlobalVariableExpression *,2> source;
  ebpfos::sourceGlobalDebug(global,source);if(source.empty())return 0;
  for(auto *description:source)
    if(description->getExpression()->getNumElements() ||
        !description->getVariable()->getAnnotations().empty() ||
        !objectParameterLayout(types,root,description->getVariable()->getType()))return 0;
  return root;
}
inline bool boundNativeMember(llvm::Value &value,unsigned target,ImageTypes &types,
    const llvm::SmallPtrSetImpl<const btf_type *> &allocated,
    const StaticDataIdentities &identities) {
  using namespace llvm;
  if(!value.getType()->isPointerTy() || value.getType()->getPointerAddressSpace())return false;
  return allStorageAlternatives(&value,types.layout,[&](Value *base,int64_t offset) {
  if(offset<0)return false;
  unsigned root=0;
  if(auto *global=dyn_cast<GlobalVariable>(base))
    root=boundNativeAllocation(*global,types,allocated,identities);
  else if(auto *call=dyn_cast<CallInst>(base)) {
    // Accept only the stock CPU-selection helpers on the bound whole native
    // template. The actual helper result stays nullable until checked by the
    // ordinary caller contract. No offset-array integer or pointer load fits.
    auto *cast=dyn_cast<ConstantExpr>(call->getCalledOperand());
    auto *id=cast && cast->getOpcode()==Instruction::IntToPtr ?
        dyn_cast<ConstantInt>(cast->getOperand(0)):nullptr;
    if(!id || (id->getZExtValue()!=153 && id->getZExtValue()!=154) ||
        call->hasOperandBundles() || call->isMustTailCall() ||
        call->arg_size()!=(id->getZExtValue()==153?2:1))return false;
    if(id->getZExtValue()==153 && !call->getArgOperand(1)->getType()->isIntegerTy(32))return false;
    auto *global=dyn_cast<GlobalVariable>(call->getArgOperand(0));
    if(!global)return false;
    root=boundNativeAllocation(*global,types,allocated,identities,true);
  }
  return root && embeddedStructAtOffset(types,root,target,offset);
  });
}
inline unsigned forwardBoundObjectConsumers(llvm::Module &module,ImageTypes &types,
                                            const char *imagePath) {
  using namespace llvm;
  SmallPtrSet<const btf_type *,16> allocated;
  for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
    auto *section=types.image.type(id);if(!btf_is_datasec(section))continue;
    auto spelling=types.image.name(id);StringRef name(spelling);
    if((!name.starts_with(".data") && !name.starts_with(".bss") &&
        !name.starts_with(".sdata") && !name.starts_with(".sbss")) ||
        name.contains("percpu") || name.contains("ro_after_init"))continue;
    for(unsigned i=0;i<btf_vlen(section);++i)
      allocated.insert(types.image.type(btf_var_secinfos(section)[i].type));
  }
  StaticDataIdentities identities(imagePath);SmallVector<CallInst *,16> calls;
  for(Function &function:module)for(Instruction &instruction:instructions(function)) {
    auto *call=dyn_cast<CallInst>(&instruction);
    auto *proto=call ? checkedNativePrototype(*call,types):nullptr;
    if(!proto || call->isMustTailCall() || !call->arg_size() || call->arg_size()>5)continue;
    bool valid=true,object=false;
    for(unsigned i=0;i<call->arg_size() && valid;++i) {
      auto *value=call->getArgOperand(i);if(value->getType()->isIntegerTy())continue;
      unsigned pointer=btf_params(proto)[i].type;
      while(pointer && btf_is_typedef(types.image.type(pointer)))pointer=types.image.type(pointer)->type;
      auto *native=types.image.type(pointer);
      unsigned target=native && btf_is_ptr(native) ? native->type:0;
      while(target && btf_is_typedef(types.image.type(target)))target=types.image.type(target)->type;
      valid=target && btf_is_struct(types.image.type(target)) &&
          boundNativeMember(*value,target,types,allocated,identities);object=true;
    }
    if(valid && object)calls.push_back(call);
  }
  if(calls.empty())return 0;
  DIBuilder debug(module,true);auto *file=debug.createFile("bound-native-object-consumers.c","/");
  auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"bound native object consumers",true,"",0);
  DebugTypes descriptions(types,debug,file,true);DenseMap<Function *,Function *> forwarders;
  unsigned count=0;
  for(auto *call:calls) {
    auto *native=call->getCalledFunction();auto found=forwarders.find(native);Function *forward=nullptr;
    if(found!=forwarders.end())forward=found->second;
    else {forward=nativeMemberForwarder(*call,types,descriptions,debug,file,unit,true);forwarders[native]=forward;}
    if(!forward)continue;
    call->setCalledFunction(forward);markNativeCall(*call,nullptr);++count;
  }
  debug.finalize();return count;
}
} // namespace ebpfos::native_set
