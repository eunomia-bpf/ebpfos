// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include <llvm/IR/Function.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/Constants.h>

namespace component_link {
inline bool definedNativeBody(const llvm::Function &function) {
  using namespace llvm;
  auto defined=[](const Value *value,auto &&self)->bool {
    if(isa<UndefValue>(value))return false;
    if(auto *constant=dyn_cast<Constant>(value))
      if(!isa<GlobalValue>(constant))for(const Use &operand:constant->operands())if(!self(operand.get(),self))return false;
    return true;
  };
  for(const auto &instruction:instructions(function))if(!isa<DbgInfoIntrinsic>(instruction))
    for(const Use &operand:instruction.operands())if(!defined(operand.get(),defined))return false;
  return true;
}
inline bool unusedNativeArgument(const llvm::Argument &argument) {
  return llvm::all_of(argument.users(),[](const llvm::User *user) {
    return llvm::isa<llvm::DbgInfoIntrinsic>(user);
  });
}
// Omit an actually unobserved suffix without constructing an executable
// adapter. Every retained formal keeps its native register position and tags.
inline llvm::Function *eraseUnusedNativeTail(llvm::Function &old) {
  using namespace llvm;
  if(old.isDeclaration() || old.isVarArg() || !old.use_empty() ||
      old.hasFnAttribute(Attribute::AllocSize) ||
      (old.getCallingConv()!=CallingConv::C && old.getCallingConv()!=CallingConv::Fast))return nullptr;
  // An observed retained source had executable poison branches. DCE on
  // undefined inputs cannot establish that its native suffix is unobserved.
  if(!definedNativeBody(old))return nullptr;
  unsigned keep=old.arg_size();
  while(keep && unusedNativeArgument(*old.getArg(keep-1)))--keep;
  if(keep==old.arg_size() || keep>5 || (keep && old.hasFnAttribute("ebpfos.scalar-tail")))return nullptr;
  auto *scope=old.getSubprogram();
  if(!scope || !scope->getType() || scope->getType()->getTypeArray().size()!=old.arg_size()+1)return nullptr;
  for(auto &argument:old.args())
    for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,Attribute::InAlloca,
        Attribute::Preallocated,Attribute::InReg,Attribute::Nest,Attribute::SwiftSelf,
        Attribute::SwiftError,Attribute::SwiftAsync})
      if(argument.hasAttribute(kind))return nullptr;
  // A surviving size relation cannot refer to an omitted formal.
  auto relation=[&](DILocalVariable *variable) {
    if(variable->getScope()!=scope || !variable->getArg() || variable->getArg()>keep)return true;
    if(!variable->getAnnotations().empty())for(const auto &operand:variable->getAnnotations()->operands()) {
      auto *node=operand.get();
      auto *pair=dyn_cast<MDTuple>(node);
      auto *kind=pair && pair->getNumOperands()==2?dyn_cast<MDString>(pair->getOperand(0)):nullptr;
      auto *value=kind?dyn_cast<MDString>(pair->getOperand(1)):nullptr;
      if(!kind || !value || kind->getString()!="btf_decl_tag")continue;
      StringRef text=value->getString();
      if(text.consume_front("arg:sz:")) {unsigned index;if(text.getAsInteger(10,index)||index>=keep)return false;}
    }
    return true;
  };
  for(auto *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))if(!relation(variable))return nullptr;
  for(auto &instruction:instructions(old)) {
    if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))if(!relation(debug->getVariable()))return nullptr;
    for(auto &value:instruction.getDbgValueRange())if(!relation(value.getVariable()))return nullptr;
  }
  auto &context=old.getContext();SmallVector<Type *,5> types;SmallVector<AttributeSet,5> attributes;
  for(unsigned i=0;i<keep;++i){types.push_back(old.getArg(i)->getType());attributes.push_back(old.getAttributes().getParamAttrs(i));}
  auto *entry=Function::Create(FunctionType::get(old.getReturnType(),types,false),old.getLinkage(),old.getAddressSpace(),"",old.getParent());
  entry->copyAttributesFrom(&old);entry->copyMetadata(&old,0);entry->takeName(&old);entry->setSubprogram(scope);
  entry->setCallingConv(CallingConv::C);
  entry->setAttributes(AttributeList::get(context,old.getAttributes().getFnAttrs().removeAttribute(context,"ebpfos.scalar-tail"),old.getAttributes().getRetAttrs(),attributes));
  entry->splice(entry->end(),&old);
  for(unsigned i=0;i<old.arg_size();++i) {
    auto *argument=old.getArg(i);
    if(i<keep){entry->getArg(i)->takeName(argument);argument->replaceAllUsesWith(entry->getArg(i));}
    // There are no executable uses. Only obsolete debug values become unknown.
    else argument->replaceAllUsesWith(PoisonValue::get(argument->getType()));
  }
  auto *revised=MDNode::replaceWithDistinct(scope->clone());ebpfos::rebaseDebugSubprogram(*entry,revised);
  SmallVector<Metadata *,6> signature,retained;
  for(unsigned i=0;i<=keep;++i)signature.push_back(scope->getType()->getTypeArray()[i]);
  revised->replaceType(DISubroutineType::get(context,scope->getType()->getFlags(),scope->getType()->getCC(),MDTuple::get(context,signature)));
  auto omitted=[&](DILocalVariable *variable){return variable->getScope()==revised && variable->getArg()>keep;};
  for(auto *node:revised->getRetainedNodes())if(!isa<DILocalVariable>(node)||!omitted(cast<DILocalVariable>(node)))retained.push_back(node);
  revised->replaceRetainedNodes(MDTuple::get(context,retained));
  SmallVector<Instruction *,8> remove;SmallVector<DPValue *,8> records;
  for(auto &instruction:instructions(entry)) {
    if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))if(omitted(debug->getVariable()))remove.push_back(debug);
    for(auto &value:instruction.getDbgValueRange())if(omitted(value.getVariable()))records.push_back(&value);
  }
  for(auto *record:records)record->eraseFromParent();
  for(auto *instruction:remove)instruction->eraseFromParent();
  entry->setMetadata("ebpfos.source.transport-abi",MDNode::get(context,{revised->getType()}));
  old.eraseFromParent();return entry;
}
}
