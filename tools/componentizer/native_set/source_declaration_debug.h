#include "llvm/IR/Constants.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/ADT/SmallVector.h"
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

// A retained type declaration does not add a runtime caller.
inline bool sourceWitnessCallers(llvm::Function &function,
                         llvm::SmallVectorImpl<llvm::CallBase *> &calls) {
  llvm::SmallVector<llvm::User *, 16> pending(function.user_begin(),
                                             function.user_end());
  llvm::SmallPtrSet<llvm::User *, 16> seen;
  bool witnessed = false;
  while (!pending.empty()) {
    llvm::User *user = pending.pop_back_val();
    if (!seen.insert(user).second) continue;
    if (auto *call = llvm::dyn_cast<llvm::CallBase>(user)) {
      if (call->getCalledOperand()->stripPointerCasts() != &function ||
          call->arg_size() != function.arg_size()) return false;
      calls.push_back(call);
    } else if (auto *global = llvm::dyn_cast<llvm::GlobalVariable>(user)) {
      if (!global->getName().starts_with("__ebpfos_source_function_type_"))
        return false;
      witnessed = true;
    } else if (llvm::isa<llvm::ConstantExpr, llvm::ConstantArray,
                         llvm::ConstantStruct>(user)) {
      pending.append(user->user_begin(), user->user_end());
    } else {
      return false;
    }
  }
  return witnessed && !calls.empty();
}

inline bool sourceWitnessArgumentRanges(llvm::Module &module) {
  bool changed = false;
  for (llvm::Function &function : module) {
    if (function.isDeclaration() || !function.hasLocalLinkage() ||
        function.isVarArg()) continue;
    llvm::SmallVector<llvm::CallBase *, 8> calls;
    if (!sourceWitnessCallers(function, calls)) continue;
    llvm::IRBuilder<> builder(&*function.getEntryBlock().getFirstInsertionPt());
    if (auto *scope = function.getSubprogram())
      builder.SetCurrentDebugLocation(llvm::DILocation::get(
          module.getContext(), scope->getLine(), 0, scope));
    for (llvm::Argument &argument : function.args()) {
      auto *type = llvm::dyn_cast<llvm::IntegerType>(argument.getType());
      if (!type || type->getBitWidth() <= 1 || type->getBitWidth() > 64)
        continue;
      unsigned bits = type->getBitWidth(), leading = bits;
      for (llvm::CallBase *call : calls) {
        llvm::KnownBits known = llvm::computeKnownBits(
            call->getArgOperand(argument.getArgNo()), module.getDataLayout());
        leading = std::min(leading, known.Zero.countLeadingOnes());
      }
      if (!leading) continue;
      llvm::APInt maximum = llvm::APInt::getLowBitsSet(bits, bits - leading);
      llvm::Value *bound = builder.CreateICmpULE(
          &argument, llvm::ConstantInt::get(type, maximum));
      builder.CreateCall(llvm::Intrinsic::getDeclaration(
          &module, llvm::Intrinsic::assume), {bound});
      changed = true;
    }
  }
  return changed;
}
}
