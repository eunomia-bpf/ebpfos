// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_source_record_arguments.h"
#include "../debug_linkage.h"

namespace ebpfos {
// Recover the physical storage view of a source void * parameter from a whole
// local debug binding. The existing complete writer proof must independently
// accept that view. This changes descriptions, not executable pointer values;
// the logical C signature remains available to callers and ABI comparisons.
inline llvm::DIType *opaqueRecordArgumentView(llvm::Argument &argument) {
  using namespace llvm;
  auto *function=argument.getParent();auto *scope=function->getSubprogram();
  auto *source=dyn_cast_or_null<DIDerivedType>(mutableStorageType(scalarArgumentSource(argument)));
  if(!scope || !source || source->getTag()!=dwarf::DW_TAG_pointer_type ||
      source->getBaseType() || !source->getAnnotations().empty() ||
      source->getDWARFAddressSpace() || source->getSizeInBits()!=64)return nullptr;
  DIType *view=nullptr;bool conflict=false;
  auto observe=[&](DILocalVariable *variable,DIExpression *expression,Value *value) {
    if(value!=&argument || variable->getArg() || expression->getNumElements() ||
        !variable->getAnnotations().empty() || variable->getScope()->getSubprogram()!=scope)return;
    auto *type=variable->getType();
    if(!writableSourceRecordType(argument,type))return;
    auto *pointer=dyn_cast<DIDerivedType>(mutableStorageType(type));
    if(!pointer || pointer->getDWARFAddressSpace())return;
    std::set<std::pair<DIType *,DIType *>> seen;
    if(view && !component_link::sameSourceType(view,type,seen))conflict=true;
    else view=type;
  };
  for(Instruction &instruction:instructions(function)) {
    if(auto *value=dyn_cast<DbgValueInst>(&instruction);value && value->getNumVariableLocationOps()==1)
      observe(value->getVariable(),value->getExpression(),value->getValue());
    for(DPValue &value:instruction.getDbgValueRange())
      if(value.isDbgValue() && value.getNumVariableLocationOps()==1)
        observe(value.getVariable(),value.getExpression(),value.getVariableLocationOp(0));
  }
  if(conflict || !view || !writableSourceRecordArgument(argument,view,false,{},true))return nullptr;
  // Keep pointer-chain and pointer-store contracts on the typed memory model.
  // This metadata repair covers scalar writers only, including forwarded
  // writers with bodies available before per-function extraction.
  SmallVector<Function *,16> pending{function};SmallPtrSet<Function *,32> seen;
  while(!pending.empty()) {
    auto *body=pending.pop_back_val();if(!seen.insert(body).second)continue;
    if(body->isDeclaration())return nullptr;
    for(Instruction &instruction:instructions(body)) {
      if(auto *load=dyn_cast<LoadInst>(&instruction))
        if(load->getType()->isPointerTy())return nullptr;
      if(auto *store=dyn_cast<StoreInst>(&instruction))
        if(store->getValueOperand()->getType()->isPointerTy())return nullptr;
      if(auto *call=dyn_cast<CallBase>(&instruction)) {
        auto *callee=call->getCalledFunction();
        if(!callee || call->isInlineAsm())return nullptr;
        if(!callee->isIntrinsic())pending.push_back(callee);
      }
    }
  }
  return view;
}
inline unsigned normalizeOpaqueRecordArgumentsOnce(llvm::Module &module) {
  using namespace llvm;
  unsigned changed=0;
  for(Function &function:module) {
    auto *scope=function.getSubprogram();
    if(function.isDeclaration() || function.isVarArg() || !scope || !scope->getType() ||
        scope->getType()->getTypeArray().size()!=function.arg_size()+1)continue;
    DenseMap<unsigned,DIType *> views;
    for(Argument &argument:function.args())
      if(auto *view=opaqueRecordArgumentView(argument))views[argument.getArgNo()+1]=view;
    if(views.empty())continue;
    if(!function.getMetadata("ebpfos.source.value-abi"))
      function.setMetadata("ebpfos.source.value-abi",MDNode::get(module.getContext(),{scope->getType()}));
    auto *revised=MDNode::replaceWithDistinct(scope->clone());
    rebaseDebugSubprogram(function,revised);scope=revised;
    SmallVector<Metadata *,8> types;
    for(Metadata *type:scope->getType()->getTypeArray())types.push_back(type);
    for(auto [index,type]:views)types[index]=type;
    DenseMap<DILocalVariable *,DILocalVariable *> variables;
    auto remap=[&](DILocalVariable *variable) {
      auto found=views.find(variable->getArg());
      if(variable->getScope()!=scope || found==views.end())return variable;
      auto [entry,inserted]=variables.try_emplace(variable,nullptr);
      if(inserted)entry->second=DILocalVariable::get(module.getContext(),scope,
          variable->getName(),variable->getFile(),variable->getLine(),found->second,
          variable->getArg(),variable->getFlags(),variable->getAlignInBits(),variable->getAnnotations());
      return entry->second;
    };
    SmallVector<Metadata *,8> retained;
    for(DINode *node:scope->getRetainedNodes())
      retained.push_back(isa<DILocalVariable>(node) ? remap(cast<DILocalVariable>(node)) : node);
    for(Instruction &instruction:instructions(function)) {
      if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(remap(value->getVariable()));
      for(DPValue &value:instruction.getDbgValueRange())value.setVariable(remap(value.getVariable()));
    }
    scope->replaceType(DISubroutineType::get(module.getContext(),scope->getType()->getFlags(),
        scope->getType()->getCC(),MDTuple::get(module.getContext(),types)));
    scope->replaceRetainedNodes(MDTuple::get(module.getContext(),retained));
    changed+=views.size();
  }
  return changed;
}
inline unsigned normalizeOpaqueRecordArguments(llvm::Module &module) {
  // A forwarded opaque callee may occur later in module order. Recover its
  // own closed view first, then let the same proof check callers. Each step
  // replaces at least one void pointee, so this terminates without a budget
  // or order-dependent permission summary.
  unsigned changed=0;
  while(unsigned count=normalizeOpaqueRecordArgumentsOnce(module))changed+=count;
  return changed;
}
} // namespace ebpfos
