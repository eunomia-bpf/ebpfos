// SPDX-License-Identifier: GPL-2.0-only
// Prototype only: one declared order for the existing explicit-check rules.
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/Error.h"
#include "llvm/Support/ErrorHandling.h"
using namespace llvm;
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo(){
 return {LLVM_PLUGIN_API_VERSION,"prototype-scheduler-check-composition",LLVM_VERSION_STRING,
 [](PassBuilder &builder){builder.registerPipelineParsingCallback(
 [&builder](StringRef name,ModulePassManager &manager,ArrayRef<PassBuilder::PipelineElement>){
  StringRef pipeline;
  if(name=="proto-scheduler-check-control")
   pipeline="proto-terminal-array-checks,proto-loaded-word-checks,verify";
  else if(name=="proto-scheduler-check-composition")
   pipeline="proto-array-checks,proto-global-word-checks,proto-percpu-operand-check,"
     "proto-atomic-word-check,proto-percpu-array-check,proto-terminal-array-checks,"
     "proto-loaded-word-checks,verify";
  else return false;
  if(auto error=builder.parsePassPipeline(manager,pipeline))
   report_fatal_error(Twine(toString(std::move(error))));
  return true;
 });}};
}
