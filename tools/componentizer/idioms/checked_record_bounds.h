// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "checked_compile_scope.h"
#include "writable_source_record_arguments.h"
#include "../component_link/exception_paths.h"
#include "../plan/asm_terminal_trap.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Support/JSON.h"

namespace ebpfos {
// A trailing source array can be an older variable-allocation idiom. Its
// nominal size alone cannot cap that allocation. A nested array followed by
// another fixed field is inside the complete enclosing object instead.
inline bool recordHasArrayTail(llvm::DIType *type,unsigned depth=0) {
  using namespace llvm;
  type=mutableStorageType(type);
  if(!type || depth>32)return true;
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record)return false;
  if(record->getTag()==dwarf::DW_TAG_array_type)return true;
  if(record->getTag()!=dwarf::DW_TAG_structure_type)return true;
  DIDerivedType *last=nullptr;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member)return true;
    if(member->isStaticMember())continue;
    if(!last || member->getOffsetInBits()>=last->getOffsetInBits())last=member;
  }
  return !last || recordHasArrayTail(last->getBaseType(),depth+1);
}
// Close a numeric fixed-record use graph before adding any check. Unknown
// calls, joins, pointer representations, escapes, multiple independent dynamic
// addresses and variable-allocation tails keep their existing contracts.
inline unsigned checkFixedRecordBounds(llvm::Module &module,ImageTypes &types) {
  using namespace llvm;
  const auto &layout=module.getDataLayout();unsigned count=0;
  SmallPtrSet<Function *,16> failures;
  if(layout.getIndexSizeInBits(0)!=64)return 0;
  for(Function &function:module) {
    if(!checkedCompileFunction(function) || function.isDeclaration() || function.hasLocalLinkage())continue;
    // A C record pointer can denote an array of records. sizeof(*p) cannot
    // bound it. Use only an existing kfunc object's checked type boundary,
    // with no sized-array contract, and require exact native/source layout.
    auto ids=types.image.find(BTF_KIND_FUNC,function.getName());
    if(ids.size()!=1 || types.hasFunctionArgumentContracts(ids.front()))continue;
    bool boundary=false;
    auto tags=types.image.storageDeclTags.find(ids.front());
    if(tags!=types.image.storageDeclTags.end())for(auto &[flag,component,name]:tags->second)
      boundary |= component==-1 && name=="bpf_kfunc";
    auto *prototype=types.image.type(types.image.type(ids.front())->type);
    if(!boundary || !prototype || !btf_is_func_proto(prototype))continue;
    bool sized=false;
    for(unsigned i=0;i<btf_vlen(prototype);++i) {
      StringRef name=btf__name_by_offset(types.image.data,btf_params(prototype)[i].name_off);
      sized |= name.ends_with("__sz") || name.ends_with("__szk");
    }
    if(sized)continue;
    for(Argument &argument:function.args()) {
      auto *source=scalarArgumentSource(argument);
      auto *record=writableSourceRecordType(argument,source);
      if(!record || !scalarSourceStorage(record) || recordHasArrayTail(record))continue;
      if(argument.getArgNo()>=btf_vlen(prototype) ||
          !types.describesParameter(btf_params(prototype)[argument.getArgNo()].type,source))continue;
      uint64_t bytes=record->getSizeInBits()/8;
      if(!bytes || bytes>UINT32_MAX)continue;
      struct Address {Value *value;int64_t offset;bool dynamic;};
      SmallVector<Address,16> pending{{&argument,0,false}};
      SmallPtrSet<Value *,32> seen;GetElementPtrInst *indexed=nullptr;
      Value *index=nullptr;int64_t start=0,scale=0;
      uint64_t end=0;bool valid=true,writes=false;
      while(valid && !pending.empty()) {
        auto state=pending.pop_back_val();
        if(!seen.insert(state.value).second){valid=false;break;}
        for(Use &use:state.value->uses()) {
          auto *user=use.getUser();
          if(isa<DbgInfoIntrinsic>(user))continue;
          if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
            if(gep->getPointerOperand()!=state.value || gep->getPointerAddressSpace()) {valid=false;break;}
            MapVector<Value *,APInt> variables;APInt constant(64,0);
            if(!gep->collectOffset(layout,64,variables,constant)) {valid=false;break;}
            int64_t offset;
            if(__builtin_add_overflow(state.offset,constant.getSExtValue(),&offset) || offset<0) {valid=false;break;}
            if(variables.empty())pending.push_back({gep,offset,state.dynamic});
            else {
              if(indexed || state.dynamic || variables.size()!=1) {valid=false;break;}
              auto &term=*variables.begin();
              if(!term.first->getType()->isIntegerTy() || term.first->getType()->getIntegerBitWidth()>64 ||
                  !term.second.isStrictlyPositive()) {valid=false;break;}
              indexed=gep;index=term.first;scale=term.second.getSExtValue();start=offset;
              pending.push_back({gep,0,true});
            }
            continue;
          }
          if(auto *cast=dyn_cast<BitCastInst>(user);cast && cast->getType()->isPointerTy()) {
            pending.push_back({cast,state.offset,state.dynamic});continue;
          }
          Type *accessType=nullptr;uint64_t width=0;bool write=false;
          if(auto *load=dyn_cast<LoadInst>(user);load && load->getPointerOperand()==state.value)accessType=load->getType();
          else if(auto *store=dyn_cast<StoreInst>(user);store && store->getPointerOperand()==state.value) {
            accessType=store->getValueOperand()->getType();write=true;
          } else if(auto *atomic=dyn_cast<AtomicRMWInst>(user);atomic && atomic->getPointerOperand()==state.value) {
            accessType=atomic->getValOperand()->getType();write=true;
          } else if(auto *atomic=dyn_cast<AtomicCmpXchgInst>(user);atomic && atomic->getPointerOperand()==state.value) {
            accessType=atomic->getCompareOperand()->getType();write=true;
          } else if(auto *call=dyn_cast<CallBase>(user)) {
            auto memory=koperationMemoryAccess(*call,use);
            if(memory){width=memory->bytes;write=memory->writes;}
          }
          if(accessType && accessType->isIntegerTy() && accessType->getIntegerBitWidth()<=64)
            width=layout.getTypeStoreSize(accessType).getFixedValue();
          if(!width || state.offset<0 || uint64_t(state.offset)>bytes || width>bytes-state.offset) {valid=false;break;}
          writes|=write;
          if(state.dynamic)end=std::max(end,uint64_t(state.offset)+width);
        }
      }
      if(!valid || !writes || !indexed || !end || uint64_t(start)>bytes || end>bytes-start)continue;
      uint64_t maximum=(bytes-start-end)/uint64_t(scale);
      auto range=writerIndexRange(index,*indexed);
      if(!range.isEmptySet() && !range.isFullSet() && !range.getSignedMin().isNegative() &&
          range.getSignedMax().getZExtValue()<=maximum)continue;
      // This is a real executable bound,not an assumed range or larger caller
      // extent. Negative indices fail the same unsigned comparison. Existing
      // source guards stay in place and normal verification checks every use.
      unsigned trap=component_link::terminalTrapDescriptor(module,types.image);
      if(!module.getNamedMetadata("ebpfos.koperation.bindings") || !trap)continue;
      auto location=indexed->getDebugLoc() ? indexed->getDebugLoc() :
          DebugLoc(DILocation::get(module.getContext(),0,0,function.getSubprogram()));
      IRBuilder<> ir(indexed);ir.SetCurrentDebugLocation(location);
      Value *word=ir.CreateSExtOrTrunc(index,ir.getInt64Ty());
      Value *outside=ir.CreateICmpUGT(word,ir.getInt64(maximum),"record.offset.outside");
      auto *terminal=SplitBlockAndInsertIfThen(outside,indexed,true);
      IRBuilder<> failure(terminal);failure.SetCurrentDebugLocation(location);
      asm_lifter::emitTerminalTrap(failure,trap);
      outs()<<json::Value(json::Object{{"fixed_record_bounds",json::Object{
          {"function",function.getName().str()},{"argument",argument.getArgNo()},
          {"bytes",bytes},{"maximum_index",maximum},{"inserted_checks",1}}}})<<'\n';
      failures.insert(&function);++count;
    }
  }
  component_link::invalidateFailureEffects(module,failures);
  return count;
}
} // namespace ebpfos
