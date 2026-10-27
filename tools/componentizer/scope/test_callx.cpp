// SPDX-License-Identifier: GPL-2.0-only
#include "callx.h"
#include "../indirect_calls/ready.h"
#include <llvm/AsmParser/Parser.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/Passes/PassPlugin.h>
#include <iostream>
int main(int argc,char **argv) {
 using namespace llvm;
 LLVMContext context;SMDiagnostic error;
 auto module=parseAssemblyString(R"(
 target triple = "bpf"
 define i64 @field(ptr %owner, i64 %argument) {
   %fn = load ptr, ptr %owner
   %result = call i64 %fn(i64 %argument)
   ret i64 %result
 }
 define i64 @selected(ptr %a, ptr %b, i1 %condition) {
   %fn = select i1 %condition, ptr %a, ptr %b
   %result = call i64 %fn()
   ret i64 %result
 }
 define i64 @parameter(ptr %fn) {
   %result = call i64 %fn()
   ret i64 %result
 }
 define i64 @helper() {
   %result = call i64 inttoptr (i64 5 to ptr)()
   ret i64 %result
 }
 define i64 @direct() {
   %result = call i64 @helper()
   ret i64 %result
 }
 )",error,context);
 if(!module){error.print("test-callx",errs());return 2;}
 auto instructionsText=[&](){std::string text;raw_string_ostream out(text);
  for(auto &function:*module)for(auto &instruction:instructions(function))instruction.print(out);
  return text;};
 auto old=instructionsText();unsigned checks=0,failures=0;
 auto check=[&](const char *name,bool ok){++checks;failures+=!ok;std::cout<<name<<','<<ok<<'\n';};
 check("stock_mode_unchanged",!ebpfos::scope::usesCallx(*module));
 ebpfos::scope::record(*module->getFunction("field"),"A");
 check("all_register_calls_preserved",ebpfos::scope::preserveCallx(*module)==3);
 check("no_instruction_rewrite",instructionsText()==old);
 check("no_native_entries",module->size()==5);
 check("immediate_helpers_distinct",!module->getFunction("helper")->getMetadata("ebpfos.verifier.scope"));
 check("direct_calls_distinct",!module->getFunction("direct")->getMetadata("ebpfos.verifier.scope"));
 check("source_options_preserved",module->getFunction("field")->getMetadata("ebpfos.verifier.scope")->getNumOperands()==2);
 check("prototype_decision_left_to_verifier",module->getFunction("parameter")->getMetadata("ebpfos.verifier.scope"));
 check("idempotent",ebpfos::scope::preserveCallx(*module)==3 &&
       module->getFunction("field")->getMetadata("ebpfos.verifier.scope")->getNumOperands()==2);
 auto clone=CloneModule(*module);
 check("extracted_module_retains_ABI",ebpfos::scope::usesCallx(*clone));
 ebpfos::requireResolvedCalls(*clone);
 check("register_call_finalization",true);
 if(argc==2) {
  auto plugin=PassPlugin::Load(argv[1]);
  if(!plugin){errs()<<toString(plugin.takeError());return 3;}
  PassBuilder builder;plugin->registerPassBuilderCallbacks(builder);
  ModuleAnalysisManager analyses;builder.registerModuleAnalyses(analyses);
  ModulePassManager pipeline;
  if(auto error=builder.parsePassPipeline(pipeline,
    "ebpfos-indirect-lower,ebpfos-checked-indirect-lower,ebpfos-checked-indirect-requests")) {
    errs()<<toString(std::move(error));return 3;
  }
  pipeline.run(*module,analyses);
  check("target_analysis_not_required",instructionsText()==old && module->size()==5);
 }

 std::cout<<"controls,"<<checks<<",failures,"<<failures<<'\n';
 return failures?1:0;
}
