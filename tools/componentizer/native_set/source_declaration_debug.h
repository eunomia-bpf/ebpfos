// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/DIBuilder.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
namespace ebpfos::native_set {
inline unsigned sourceDeclarationDebug(llvm::Module &module) {
 using namespace llvm;
 SmallVector<GlobalVariable *,16> witnesses;
 for(auto &global:module.globals())
  if(global.getName().starts_with("__ebpfos_source_decl_"))witnesses.push_back(&global);
 if(witnesses.empty())return 0;
 DIBuilder debug(module,true);SmallPtrSet<Metadata *,16> removed;
 SmallPtrSet<GlobalVariable *,16> described;
 for(auto &global:module.globals()) {
  SmallVector<DIGlobalVariableExpression *,2> existing;global.getDebugInfo(existing);
  if(!existing.empty())described.insert(&global);
 }
 for(auto *witness:witnesses) {
  auto *target=witness->hasInitializer() ? witness->getInitializer()->stripPointerCasts():nullptr;
  auto *object=dyn_cast_or_null<GlobalVariable>(target);
  auto *function=dyn_cast_or_null<Function>(target);
  SmallVector<DIGlobalVariableExpression *,2> descriptions;witness->getDebugInfo(descriptions);
  if((!object && !function) || descriptions.size()!=1)
   report_fatal_error("invalid source extern declaration witness");
  auto *value=descriptions[0];auto *variable=value->getVariable();
  auto *pointer=dyn_cast_or_null<DIDerivedType>(variable->getType());
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
     !pointer->getBaseType() || value->getExpression()->getNumElements())
   report_fatal_error("invalid source extern declaration type");
  if(function) {
   DIType *declared=pointer->getBaseType();
   // Function typedefs and qualifiers retain the underlying C prototype.
   while(auto *derived=dyn_cast_or_null<DIDerivedType>(declared)) {
    unsigned tag=derived->getTag();
    if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
       tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
    declared=derived->getBaseType();
   }
   auto *signature=dyn_cast_or_null<DISubroutineType>(declared);
   if(!signature)
    report_fatal_error(Twine("invalid source function declaration type: ")+function->getName());
   if(function->isDeclaration()) {
    if(!function->getSubprogram()) {
     auto *scope=debug.createFunction(variable->getScope(),
        witness->getName().drop_front(StringRef("__ebpfos_source_decl_").size()),
        function->getName(),variable->getFile(),variable->getLine(),signature,
        variable->getLine(),DINode::FlagPrototyped,DISubprogram::SPFlagZero);
     function->setSubprogram(scope);
    }
    if(!function->getMetadata("ebpfos.source.value-abi"))
     function->setMetadata("ebpfos.source.value-abi",MDNode::get(module.getContext(),
         {function->getSubprogram()->getType()}));
   }
  } else {
  // A differently named extern can have the same assembler symbol as a
  // definition in this TU. Its genuine definition remains authoritative.
  // Retain every extern alias witness; consumers must not silently choose
  // the first C type when several names bind the same assembler symbol.
  if(object->isDeclaration() && !described.contains(object)) {
   auto *decl=debug.createGlobalVariableExpression(variable->getScope(),witness->getName().drop_front(StringRef("__ebpfos_source_decl_").size()),
       object->getName(),variable->getFile(),variable->getLine(),pointer->getBaseType(),
       false,false,nullptr,nullptr,nullptr,0,variable->getAnnotations());
   object->addDebugInfo(decl);
  }
  }
  removed.insert(value);
  removeFromUsedLists(module,[&](Constant *entry){return entry->stripPointerCasts()==witness;});
  witness->removeDeadConstantUsers();
  if(!witness->use_empty())report_fatal_error("source declaration witness has executable uses");
  witness->eraseFromParent();
 }
 debug.finalize();
 if(auto *units=module.getNamedMetadata("llvm.dbg.cu"))for(auto *node:units->operands()) {
  auto *unit=cast<DICompileUnit>(node);SmallVector<Metadata *,16> globals;
  for(auto *value:unit->getGlobalVariables())if(!removed.contains(value))globals.push_back(value);
  unit->replaceGlobalVariables(MDTuple::get(module.getContext(),globals));
 }
 return witnesses.size();
}
}
