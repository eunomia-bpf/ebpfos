// SPDX-License-Identifier: GPL-2.0-only
#include "route_contracts.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
#include "llvm/Support/MemoryBuffer.h"
using namespace llvm;
namespace {
struct RouteContracts : PassInfoMixin<RouteContracts> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_ROUTE_BTF"), *symbol=std::getenv("EBPFOS_ROUTE_SYMBOL"), *cohort=std::getenv("EBPFOS_ROUTE_COHORT");
    if(!path)report_fatal_error("EBPFOS_ROUTE_BTF must name the matching image");
    ebpfos::BTF btf(path);if(!btf.data)report_fatal_error(Twine(btf.error));
    std::set<std::string> selected;
    if(cohort) {
      auto buffer=MemoryBuffer::getFile(cohort);if(!buffer)report_fatal_error("cannot read contract cohort");
      SmallVector<StringRef> lines;(*buffer)->getBuffer().split(lines,'\n');
      for(auto line:lines)if(!line.trim().empty())selected.insert(line.trim().str());
    }
    json::Object report;
    for(auto &fn:module) {
      if(fn.isDeclaration() || (symbol && fn.getName()!=symbol) || (cohort && !selected.count(fn.getName().str())))continue;
      auto contracts=ebpfos::analyze(fn,btf);
      if(!symbol && !cohort && !contracts.signature)continue;
      report[fn.getName()]=ebpfos::json(contracts);

    }
    outs()<<json::Value(std::move(report))<<'\n';
    return PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-route-contracts",LLVM_VERSION_STRING,
    [](PassBuilder &builder){builder.registerPipelineParsingCallback(
      [](StringRef name,ModulePassManager &pm,ArrayRef<PassBuilder::PipelineElement>){
        if(name=="ebpfos-route-contracts") {
          pm.addPass(RouteContracts{});return true;
        }return false;
      });}};
}
