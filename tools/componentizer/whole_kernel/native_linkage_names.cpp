// SPDX-License-Identifier: GPL-2.0-only
// Keep native linkage names and original boot captures for compiled readers.
#include "../debug_linkage.h"
#include "../plan/runtime_capture.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/ToolOutputFile.h"
#include <cstdlib>
using namespace llvm;
namespace {
struct NativeLinkageNames : PassInfoMixin<NativeLinkageNames> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    bool changed=runtime_capture::lowerInitializers(module,true)!=0;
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
    // Private assembler labels disappear from the ELF symbol table. Keep a
    // local object symbol when a real named C declaration still describes
    // these bytes; anonymous literals keep their ordinary private linkage.
    // Retain the final linkage in debug data for file and function statics,
    // including functions whose native debug scope disappears after inlining.
    // No instruction, initializer, allocation extent or source type changes.
    DenseMap<DIGlobalVariable *,GlobalVariable *> owners;
    for(GlobalVariable &global:module.globals())if(global.hasInitializer()) {
      SmallVector<DIGlobalVariableExpression *,2> descriptions;global.getDebugInfo(descriptions);
      for(auto *description:descriptions) {
        auto *variable=description->getVariable();
        if(!variable->isLocalToUnit() || variable->getName().empty())continue;
        if(global.isConstant() && global.hasPrivateLinkage()) {
          global.setLinkage(GlobalValue::InternalLinkage);changed=true;
        }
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
    return changed?PreservedAnalyses::none():PreservedAnalyses::all();
  }
};
// The eBPF compiler must start from the same configured source as native
// code. sizeof and pointer strides may already be constants here: they
// cannot be recovered by relocating field accesses in an older module.
// Capture only the final full-LTO module, after the native preparation
// passes, rather than publishing one frontend unit or all lld temporaries.
struct NativeSource : PassInfoMixin<NativeSource> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_NATIVE_SOURCE_IR");
    if(!path || !*path)return PreservedAnalyses::all();
    std::error_code error;
    ToolOutputFile output(path,error,sys::fs::OF_None);
    if(error)report_fatal_error(Twine("cannot write native source IR: ")+error.message());
    WriteBitcodeToFile(module,output.os());
    output.os().flush();
    if(output.os().has_error())report_fatal_error("cannot write native source IR");
    output.keep();
    return PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"native-linkage-names",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerFullLinkTimeOptimizationLastEPCallback(
        [](ModulePassManager &passes,OptimizationLevel){
          passes.addPass(NativeLinkageNames());
          passes.addPass(NativeSource());
        });
      builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &passes,
          ArrayRef<PassBuilder::PipelineElement>) {
        if(name!="wk-native-linkage-names")return false;
        passes.addPass(NativeLinkageNames());return true;
      });
    }};
}
