// Inline the selected component body into its diagnostic entry caller.
// This preserves the source operations while keeping caller-created pointer
// graphs in the same BPF stack frame for the stock verifier.
#include <llvm/IR/Function.h>
#include <llvm/IR/DebugInfo.h>
#include <llvm/IR/Module.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/Passes/PassPlugin.h>
#include <llvm/Transforms/Utils/ValueMapper.h>
#include <cstdlib>

using namespace llvm;

// CloneFunctionInto can copy a retained-node tuple whose local variables
// still belong to the original subprogram. LLVM 18's DWARF writer then adds
// that foreign abstract scope while iterating its scope vector and crashes.
// Remap the copied tuple to its owner, retaining the variables and types.
static bool repairRetainedScopes(Module &module) {
  DebugInfoFinder finder;
  finder.processModule(module);
  bool changed = false;
  for (DISubprogram *subprogram : finder.subprograms()) {
    ValueToValueMapTy values;
    bool foreign = false;
    for (DINode *node : subprogram->getRetainedNodes()) {
      DILocalScope *scope = nullptr;
      if (auto *variable = dyn_cast<DILocalVariable>(node))
        scope = variable->getScope();
      else if (auto *label = dyn_cast<DILabel>(node))
        scope = label->getScope();
      DISubprogram *owner = scope ? scope->getSubprogram() : nullptr;
      if (owner && owner != subprogram &&
          owner->getName() == subprogram->getName() &&
          owner->getFile() == subprogram->getFile()) {
        values.MD()[owner] = TrackingMDRef(subprogram);
        foreign = true;
      }
    }
    if (!foreign) continue;
    auto *retained = MapMetadata(subprogram->getRetainedNodes().get(), values);
    subprogram->replaceRetainedNodes(cast<MDTuple>(retained));
    changed = true;
  }
  return changed;
}

class RetainedScopesPass : public PassInfoMixin<RetainedScopesPass> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    return repairRetainedScopes(module) ? PreservedAnalyses::none()
                                        : PreservedAnalyses::all();
  }
};

class EntryInlinePass : public PassInfoMixin<EntryInlinePass> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    bool repaired = repairRetainedScopes(module);
    const char *name = std::getenv("P_ROOT_TARGET");
    Function *target = name ? module.getFunction(name) : nullptr;
    if (!target || target->isDeclaration())
      return repaired ? PreservedAnalyses::none() : PreservedAnalyses::all();
    target->removeFnAttr(Attribute::NoInline);
    target->addFnAttr(Attribute::AlwaysInline);
    return PreservedAnalyses::none();
  }
};

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "p-entry-inline", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &manager,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name == "p-retained-debug-scopes") {
                    manager.addPass(RetainedScopesPass());
                    return true;
                  }
                  if (name != "p-entry-inline") return false;
                  manager.addPass(EntryInlinePass());
                  return true;
                });
          }};
}
