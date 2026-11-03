// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Metadata.h"
#include "../debug_linkage.h"
#include <set>
namespace ebpfos {
inline bool isSideStorage(llvm::GlobalVariable &global,bool requireBound=false) {
 using namespace llvm;
 auto *role=global.getMetadata("ebpfos.side.storage");
 if(!role||role->getNumOperands()!=3)return false;
 auto *value=dyn_cast<ValueAsMetadata>(role->getOperand(0));
 auto *object=value?dyn_cast<GlobalVariable>(value->getValue()):nullptr;
 auto *field=dyn_cast<MDString>(role->getOperand(1));
 auto *key=dyn_cast<MDString>(role->getOperand(2));
 if(!object||object==&global||!object->isDeclaration()||!field||field->getString().empty()||!key||key->getString().empty()||
    !global.hasInitializer()||!isa<ConstantInt>(global.getInitializer())||!global.getValueType()->isIntegerTy()||
    global.isConstant()||global.isThreadLocal()||global.getAddressSpace())return false;
 auto suffix=(key->getString()+"."+field->getString()).str();
 return global.getSection()==".data.side."+suffix &&
     (!requireBound||(object->getSection()==".ksyms"&&object->getName()==key->getString()));
}
inline void bindSideStorage(llvm::GlobalVariable &global) {
 using namespace llvm;
 if(!isSideStorage(global))return;
 auto *role=global.getMetadata("ebpfos.side.storage");
 auto *object=cast<GlobalVariable>(cast<ValueAsMetadata>(role->getOperand(0))->getValue());
 if(object->getSection()!=".ksyms")return;
 auto *field=cast<MDString>(role->getOperand(1));
 global.setSection((".data.side."+object->getName()+"."+field->getString()).str());
 global.setMetadata("ebpfos.side.storage",MDNode::get(global.getContext(),
  {ValueAsMetadata::get(object),field,MDString::get(global.getContext(),object->getName())}));
}
inline void bindSideWrites(llvm::Function &function) {
 using namespace llvm;
 auto *writes=function.getMetadata("ebpfos.side.writes");auto *scope=function.getSubprogram();
 if(!writes||!scope)return;
 SmallVector<Metadata *,8> annotations(scope->getAnnotations().begin(),scope->getAnnotations().end());
 std::set<std::string> tags;
 for(auto &entry:writes->operands()) {
  auto *row=dyn_cast<MDNode>(entry);if(!row||row->getNumOperands()!=2)continue;
  auto *value=dyn_cast<ValueAsMetadata>(row->getOperand(0));
  auto *object=value?dyn_cast<GlobalVariable>(value->getValue()):nullptr;
  auto *field=dyn_cast<MDString>(row->getOperand(1));
  if(!object||!field||object->getSection()!=".ksyms")continue;
  tags.insert(("component.write/"+object->getName()+"/"+field->getString()).str());
 }
 if(tags.empty())return;
 for(auto &tag:tags)annotations.push_back(MDNode::get(function.getContext(),
  {MDString::get(function.getContext(),"btf_decl_tag"),MDString::get(function.getContext(),tag)}));
 auto *replacement=DISubprogram::getDistinct(function.getContext(),scope->getScope(),scope->getName(),scope->getLinkageName(),
  scope->getFile(),scope->getLine(),scope->getType(),scope->getScopeLine(),scope->getContainingType(),scope->getVirtualIndex(),
  scope->getThisAdjustment(),scope->getFlags(),scope->getSPFlags(),scope->getUnit(),scope->getTemplateParams(),scope->getDeclaration(),
  scope->getRetainedNodes(),scope->getThrownTypes(),MDTuple::get(function.getContext(),annotations),scope->getTargetFuncName());
 rebaseDebugSubprogram(function,replacement);
 function.setMetadata("ebpfos.side.writes",nullptr);
}

}
