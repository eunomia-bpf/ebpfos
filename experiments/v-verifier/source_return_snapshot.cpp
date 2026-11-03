// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic: original frontend bodies, before native entry instrumentation.
#include "../../tools/componentizer/btf/source_return_types.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/MD5.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <cstdlib>
using namespace llvm;
namespace {
static void snapshot(Module &source, StringRef directory, StringRef arm, StringRef suffix) {
  auto module = CloneModule(source);
  PassBuilder builder;
  LoopAnalysisManager loops; FunctionAnalysisManager functions;
  CGSCCAnalysisManager calls; ModuleAnalysisManager modules;
  builder.registerModuleAnalyses(modules); builder.registerCGSCCAnalyses(calls);
  builder.registerFunctionAnalyses(functions); builder.registerLoopAnalyses(loops);
  builder.crossRegisterProxies(loops, functions, calls, modules);
  auto pipeline = builder.buildPerModuleDefaultPipeline(OptimizationLevel::O2);
  pipeline.run(*module, modules);
  if (verifyModule(*module, &errs())) report_fatal_error("invalid optimized diagnostic source snapshot");
  std::error_code error;
  raw_fd_ostream out((directory + "/" + arm + "-" + suffix + ".bc").str(), error);
  if (error) report_fatal_error(Twine(error.message()));
  WriteBitcodeToFile(*module, out);
}
struct Snapshots : PassInfoMixin<Snapshots> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *directory = std::getenv("EBPFOS_SOURCE_RETURN_SNAPSHOTS");
    const char *cohort = std::getenv("EBPFOS_ROUTE_COHORT");
    if (!directory || !cohort) return PreservedAnalyses::all();
    auto file = MemoryBuffer::getFile(cohort);
    if (!file) report_fatal_error("cannot read snapshot cohort");
    SmallVector<StringRef> names; (*file)->getBuffer().split(names, '\n');
    bool selected = false;
    for (auto name : names)
      if (auto *function = module.getFunction(name.trim())) selected |= !function->isDeclaration();
    if (!selected) return PreservedAnalyses::all();
    MD5 digest; digest.update(module.getModuleIdentifier()); MD5::MD5Result result; digest.final(result);
    SmallString<32> suffix; MD5::stringifyResult(result, suffix);
    snapshot(module, directory, "control", suffix);
    auto typed = CloneModule(module); unsigned count = ebpfos::carrySourceReturnTypes(*typed);
    snapshot(*typed, directory, "typed", suffix);
    errs() << "source_return_snapshot\t" << module.getModuleIdentifier() << '\t' << count << '\n';
    return PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-source-return-snapshots", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineStartEPCallback([](ModulePassManager &passes, OptimizationLevel) {
        passes.addPass(Snapshots());
      });
    }};
}
