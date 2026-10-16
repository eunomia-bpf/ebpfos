// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Constants.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/Metadata.h"
#include "llvm/IR/Module.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <map>

namespace ebpfos {
// Publication references identify code exports; they never materialize a
// source function address in data. Prototype checks still use source BTF.
inline uint64_t sourceFunctionIdentity(const llvm::Function &function) {
  uint64_t identity=14695981039346656037ULL;
  for(unsigned char ch:function.getName()){identity^=ch;identity*=1099511628211ULL;}
  return identity;
}
struct StaticTargetReferences {
  llvm::Module &module;
  llvm::StructType *type;
  struct Entry {uint64_t identity;unsigned prototype;llvm::Function *function;};
  std::map<std::string,Entry> entries;
  std::map<uint64_t,llvm::Function *> identities;
  explicit StaticTargetReferences(llvm::Module &module):module(module),type(
    llvm::StructType::get(module.getContext(),{llvm::Type::getInt64Ty(module.getContext()),
      llvm::Type::getInt32Ty(module.getContext())})) {}
  llvm::Constant *reference(llvm::Function &function,unsigned prototype) {
    using namespace llvm;
    auto identity=sourceFunctionIdentity(function);
    if(!identity || (identities.count(identity) && identities.at(identity)!=&function))
      report_fatal_error("static target function identity collision");
    identities[identity]=&function;
    auto inserted=entries.emplace(function.getName().str(),Entry{identity,prototype,&function});
    if(!inserted.second && inserted.first->second.prototype!=prototype)
      report_fatal_error("static target source prototype differs between references");
    auto &context=module.getContext();
    return ConstantStruct::get(type,{ConstantInt::get(Type::getInt64Ty(context),identity),
      ConstantInt::get(Type::getInt32Ty(context),prototype)});
  }
  template<class Prototype>
  void replaceTargetArrays(llvm::ArrayRef<llvm::GlobalVariable *> arrays,Prototype prototype) {
    using namespace llvm;
    for(auto *old:arrays) {
      SmallVector<Constant *> values;
      auto *storage=cast<ArrayType>(old->getValueType());
      for(unsigned index=0;index<storage->getNumElements();++index) {
        auto *target=cast<Function>(old->getInitializer()->getAggregateElement(index));
        values.push_back(reference(*target,prototype(target)));
      }
      auto *array=ArrayType::get(type,values.size());
      auto *replacement=new GlobalVariable(module,array,true,old->getLinkage(),ConstantArray::get(array,values));
      replacement->takeName(old);replacement->setSection(old->getSection());
      old->replaceAllUsesWith(replacement);old->eraseFromParent();
    }
  }
  // The initial/selected state is publication metadata too. Convert it only
  // after trampoline replacement, so a binding used as another binding's
  // initial target retains that binding's identity rather than its old stub.
  template<class Prototype>
  void replaceBindingStates(llvm::GlobalVariable &old,Prototype prototype) {
    using namespace llvm;
    auto *array=cast<ArrayType>(old.getValueType());
    auto *record=cast<StructType>(array->getElementType());
    SmallVector<Type *> fields(record->elements());fields[2]=type;fields[3]=type;
    auto *replacementRecord=StructType::get(module.getContext(),fields);
    SmallVector<Constant *> rows;
    for(unsigned index=0;index<array->getNumElements();++index) {
      auto *row=cast<ConstantStruct>(old.getInitializer()->getAggregateElement(index));
      SmallVector<Constant *> values;
      for(auto &field:row->operands())values.push_back(cast<Constant>(field));
      auto identity=cast<ConstantInt>(cast<ConstantStruct>(values[0])->getOperand(0))->getZExtValue();
      auto *entry=identities.at(identity);
      // Keep the exact source state, including an unrepresentable literal,
      // without emitting another stored code address. Unresolved states have
      // an open binding and cannot be published by the normal binding pass.
      entry->setMetadata("ebpfos.binding.initial",MDNode::get(module.getContext(),
        ConstantAsMetadata::get(values[2])));
      for(unsigned state:{2u,3u}) {
        if(auto *target=dyn_cast<Function>(values[state]->stripPointerCastsAndAliases()))
          values[state]=reference(*target,prototype(target));
        else if(isa<ConstantPointerNull>(values[state]))
          values[state]=ConstantStruct::get(type,{ConstantInt::get(Type::getInt64Ty(module.getContext()),0),values[4]});
        else values[state]=ConstantAggregateZero::get(type);
      }
      rows.push_back(ConstantStruct::get(replacementRecord,values));
    }
    auto *replacementType=ArrayType::get(replacementRecord,rows.size());
    auto *replacement=new GlobalVariable(module,replacementType,true,old.getLinkage(),
      ConstantArray::get(replacementType,rows));
    replacement->takeName(&old);replacement->setSection(old.getSection());
    old.replaceAllUsesWith(replacement);old.eraseFromParent();
  }
  static llvm::Constant *publishedReference(llvm::Module &module,llvm::Function &target,
                                            llvm::StructType *type) {
    using namespace llvm;
    if(auto *references=module.getNamedMetadata("ebpfos.static.function.references"))
      for(auto *row:references->operands()) {
        auto *function=row->getNumOperands()==3 ? dyn_cast_or_null<ValueAsMetadata>(row->getOperand(2)) : nullptr;
        if(!function || function->getValue()!=&target)continue;
        return ConstantStruct::get(type,{cast<ConstantAsMetadata>(row->getOperand(0))->getValue(),
          cast<ConstantAsMetadata>(row->getOperand(1))->getValue()});
      }
    report_fatal_error("selected binding target has no typed publication reference");
  }
  void publish() {
    using namespace llvm;
    auto &context=module.getContext();auto *word=Type::getInt64Ty(context),*integer=Type::getInt32Ty(context);
    auto *metadata=module.getOrInsertNamedMetadata("ebpfos.static.function.references");
    auto *rowType=StructType::get(context,{word,integer,PointerType::getUnqual(context)});
    SmallVector<Constant *> rows;
    for(auto &[name,entry]:entries) {
      auto *identity=ConstantInt::get(word,entry.identity),*prototype=ConstantInt::get(integer,entry.prototype);
      metadata->addOperand(MDNode::get(context,{ConstantAsMetadata::get(identity),
        ConstantAsMetadata::get(prototype),ValueAsMetadata::get(entry.function)}));
      auto *text=ConstantDataArray::getString(context,name,true);
      auto *storage=new GlobalVariable(module,text->getType(),true,GlobalValue::PrivateLinkage,
        text,"__ebpfos_static_function_name");
      storage->setUnnamedAddr(GlobalValue::UnnamedAddr::Global);
      storage->setSection(".ebpfos.bindings.function_names");
      rows.push_back(ConstantStruct::get(rowType,{identity,prototype,storage}));
    }
    auto *array=ArrayType::get(rowType,rows.size());
    auto *table=new GlobalVariable(module,array,true,GlobalValue::ExternalLinkage,
      ConstantArray::get(array,rows),"__ebpfos_static_function_references");
    table->setSection(".ebpfos.bindings.function_refs");appendToCompilerUsed(module,{table});
  }
};
} // namespace ebpfos
