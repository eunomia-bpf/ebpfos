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
