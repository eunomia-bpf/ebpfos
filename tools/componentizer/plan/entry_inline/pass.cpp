// Inline the selected component body into its diagnostic entry caller.
// This preserves the source operations while keeping caller-created pointer
// graphs in the same BPF stack frame for the stock verifier.
#include <llvm/IR/Function.h>
#include <llvm/IR/Module.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/Passes/PassPlugin.h>
#include <cstdlib>

using namespace llvm;

class EntryInlinePass : public PassInfoMixin<EntryInlinePass> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *name = std::getenv("P_ROOT_TARGET");
    Function *target = name ? module.getFunction(name) : nullptr;
    if (!target || target->isDeclaration()) return PreservedAnalyses::all();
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
                  if (name != "p-entry-inline") return false;
                  manager.addPass(EntryInlinePass());
                  return true;
                });
          }};
}
