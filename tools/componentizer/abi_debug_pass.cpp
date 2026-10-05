// SPDX-License-Identifier: GPL-2.0-only
// Describe generated ABI parameters so LLVM emits valid defined-function BTF.
#include "llvm/ADT/SmallBitVector.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/PassManager.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Transforms/Utils/ValueMapper.h"

using namespace llvm;
namespace {
struct AbiDebug : PassInfoMixin<AbiDebug> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    DIBuilder debug(module, true);
    bool changed = false;
    for (Function &function : module) {
      DISubprogram *scope = function.getSubprogram();
      if (function.isDeclaration() || !scope || !scope->getType()) continue;
      // Internalization changes the callable interface. BTF must describe
      // actual private subprograms as static and real exports as global.
      // A source-level flag left on an internalized helper is not its ABI.
      if (scope->isLocalToUnit() != function.hasLocalLinkage()) {
        auto flags = DISubprogram::DISPFlags(
            function.hasLocalLinkage() ?
                scope->getSPFlags() | DISubprogram::SPFlagLocalToUnit :
                scope->getSPFlags() & ~DISubprogram::SPFlagLocalToUnit);
        auto *revised = DISubprogram::getDistinct(
            module.getContext(), scope->getScope(), scope->getName(),
            scope->getLinkageName(), scope->getFile(), scope->getLine(),
            scope->getType(), scope->getScopeLine(), scope->getContainingType(),
            scope->getVirtualIndex(), scope->getThisAdjustment(), scope->getFlags(),
            flags, scope->getUnit(), scope->getTemplateParams(),
            scope->getDeclaration(), nullptr, scope->getThrownTypes(),
            scope->getAnnotations(), scope->getTargetFuncName());
        ValueToValueMapTy map;
        map.MD()[scope] = TrackingMDRef(revised);
        revised->replaceRetainedNodes(cast_or_null<MDTuple>(
            MapMetadata(scope->getRetainedNodes().get(), map, RF_IgnoreMissingLocals)));
        for (Instruction &instruction : instructions(function))
          RemapInstruction(&instruction, map, RF_IgnoreMissingLocals);
        function.setSubprogram(revised);
        scope = revised;
        errs() << "abi_debug_linkage\t" << function.getName() << '\t'
               << (function.hasLocalLinkage() ? "static" : "global") << '\n';
        changed = true;
      }
      auto types = scope->getType()->getTypeArray();
      if (types.size() != function.arg_size() + 1) continue;
      SmallBitVector named(function.arg_size());
      SmallVector<Metadata *, 8> retained;
      for (DINode *node : scope->getRetainedNodes()) {
        retained.push_back(node);
        if (auto *variable = dyn_cast<DILocalVariable>(node)) {
          unsigned index = variable->getArg();
          if (index && index <= named.size() && !variable->getName().empty())
            named.set(index - 1);
        }
      }
      for (Instruction &instruction : instructions(function))
        if (auto *description = dyn_cast<DbgVariableIntrinsic>(&instruction)) {
          DILocalVariable *variable = description->getVariable();
          unsigned index = variable->getArg();
          if (variable->getScope() == scope && index && index <= named.size() &&
              !variable->getName().empty()) named.set(index - 1);
        }
      for (Argument &argument : function.args()) {
        unsigned index = argument.getArgNo();
        if (named[index]) continue;
        auto *type = dyn_cast_or_null<DIType>(types[index + 1]);
        // ABI lowering must supply the real type. Names cannot repair an
        // absent prototype, and must not invent pointer authority.
        if (!type) continue;
        auto *variable = debug.createParameterVariable(
            scope, "ebpfos_arg" + std::to_string(index + 1), index + 1,
            scope->getFile(), scope->getLine(), type, true);
        // LLVM's BTF emitter uses retained parameter descriptions. DIBuilder
        // does not append to a subprogram's already finalized retainedNodes.
        retained.push_back(variable);
        scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
        debug.insertDbgValueIntrinsic(
            &argument, variable, debug.createExpression(),
            DILocation::get(module.getContext(), scope->getLine(), 0, scope),
            &*function.getEntryBlock().getFirstInsertionPt());
        errs() << "abi_debug_parameter\t" << function.getName() << '\t'
               << index + 1 << '\n';
        changed = true;
      }
    }
    debug.finalize();
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-abi-debug", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-abi-debug") return false;
                  passes.addPass(AbiDebug());
                  return true;
                });
          }};
}
