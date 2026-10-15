// SPDX-License-Identifier: GPL-2.0-only
#include "forward_varargs.h"
#include "llvm/IR/PassManager.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FormatVariadic.h"
namespace {
struct ForwardVariadic : llvm::PassInfoMixin<ForwardVariadic> {
  llvm::PreservedAnalyses run(llvm::Module &module,llvm::ModuleAnalysisManager &) {
    const char *definition=std::getenv("EBPFOS_NATIVE_SET");
    if(!definition)return llvm::PreservedAnalyses::all();
    auto result=ebpfos::native_set::forwardVariadicCalls(module,ebpfos::native_set::read(definition));
    auto count=result.getInteger("forwarded_calls").value_or(0);
    llvm::outs()<<llvm::formatv("{0}\n",llvm::json::Value(std::move(result)));
    if(llvm::verifyModule(module,&llvm::errs()))llvm::report_fatal_error("invalid variadic forwarding");
    return count?llvm::PreservedAnalyses::none():llvm::PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK llvm::PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"native-varargs-forwarding",LLVM_VERSION_STRING,
    [](llvm::PassBuilder &builder){builder.registerPipelineParsingCallback(
      [](llvm::StringRef name,llvm::ModulePassManager &manager,llvm::ArrayRef<llvm::PassBuilder::PipelineElement>){
        if(name!="ebpfos-native-forward-varargs")return false;
        manager.addPass(ForwardVariadic());return true;
      });}};
}
