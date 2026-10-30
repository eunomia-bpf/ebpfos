// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "debug_linkage.h"
#include "llvm/IR/Module.h"

namespace ebpfos {
// Keep one native spelling in ELF, DWARF and the BTF built from DWARF.
// Both native-source and AOT producers call this after whole-image LTO.
inline bool retainNativeLinkageNames(llvm::Module &module) {
  using namespace llvm;
    bool changed=false;
    for (Function &function:module) {
      auto *scope=function.getSubprogram();
      if (function.isDeclaration() || !scope || scope->getLinkageName()==function.getName()) continue;
      auto *replacement=DISubprogram::getDistinct(module.getContext(),scope->getScope(),
          scope->getName(),function.getName(),scope->getFile(),scope->getLine(),scope->getType(),
          scope->getScopeLine(),scope->getContainingType(),scope->getVirtualIndex(),
          scope->getThisAdjustment(),scope->getFlags(),scope->getSPFlags(),scope->getUnit(),
          scope->getTemplateParams(),scope->getDeclaration(),nullptr,scope->getThrownTypes(),
          scope->getAnnotations(),scope->getTargetFuncName());
      ebpfos::rebaseDebugSubprogram(function,replacement);changed=true;
    }
    // Constant merging can place a C variable in a private constant pool.
    // Private assembler labels disappear from the ELF symbol table. Every
    // original allocation, including anonymous constants, needs a local
    // symbol for the other backend and the runtime to bind in this object.
    // Retain the final linkage in debug data for file and function statics,
    // including functions whose native debug scope disappears after inlining.
    // No instruction, initializer, allocation extent or source type changes.
    DenseMap<DIGlobalVariable *,GlobalVariable *> owners;
    for(GlobalVariable &global:module.globals())if(global.hasInitializer()) {
      if(global.hasPrivateLinkage() && !global.getName().starts_with("llvm.")) {
        global.setLinkage(GlobalValue::InternalLinkage);changed=true;
      }
      SmallVector<DIGlobalVariableExpression *,2> descriptions;global.getDebugInfo(descriptions);
      for(auto *description:descriptions) {
        auto *variable=description->getVariable();
        if(!variable->isLocalToUnit() || variable->getName().empty())continue;
        auto [where,inserted]=owners.try_emplace(variable,&global);
        if(!inserted && where->second!=&global)where->second=nullptr;
      }
    }
    DenseMap<DIGlobalVariableExpression *,DIGlobalVariableExpression *> replacements;
    for(auto &[variable,global]:owners) {
      if(!global || variable->getLinkageName()==global->getName())continue;
      auto *next=DIGlobalVariable::getDistinct(module.getContext(),variable->getScope(),
          variable->getName(),global->getName(),variable->getFile(),variable->getLine(),
          variable->getType(),variable->isLocalToUnit(),variable->isDefinition(),
          variable->getStaticDataMemberDeclaration(),variable->getTemplateParams(),
          variable->getAlignInBits(),variable->getAnnotations());
      SmallVector<DIGlobalVariableExpression *,2> descriptions;global->getDebugInfo(descriptions);
      global->eraseMetadata(LLVMContext::MD_dbg);
      for(auto *description:descriptions) {
        auto *replacement=description;
        if(description->getVariable()==variable) {
          replacement=DIGlobalVariableExpression::get(module.getContext(),next,description->getExpression());
          replacements[description]=replacement;
        }
        global->addDebugInfo(replacement);
      }
      changed=true;
    }
    if(auto *units=module.getNamedMetadata("llvm.dbg.cu"))for(auto *operand:units->operands()) {
      auto *unit=cast<DICompileUnit>(operand);SmallVector<Metadata *,16> globals;
      bool revised=false;
      for(auto *description:unit->getGlobalVariables()) {
        auto found=replacements.find(description);revised|=found!=replacements.end();
        globals.push_back(found==replacements.end()?description:found->second);
      }
      if(revised)unit->replaceGlobalVariables(MDTuple::get(module.getContext(),globals));
    }
    return changed;
}
} // namespace ebpfos
