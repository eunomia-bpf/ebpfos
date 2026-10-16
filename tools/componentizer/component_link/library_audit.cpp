// SPDX-License-Identifier: GPL-2.0-only
// Audit ordinary component calls and the image-local instruction relocations
// retained in compiled IR. No bytecode, bodies or contracts are rewritten.
#include "../btf_image.h"
#include "undefined_operand.h"
#include "../plan/koperation_result.h"
#include "../idioms/checked_loop_backedges.h"
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Module.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <map>
#include <set>
#include <fstream>
#include <regex>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc<3 || (argc-3)%2){errs()<<"usage: library-audit COMPONENT.bc IMAGE_BTF [--entry-load-refusal VERIFIER_LOG]...\n";return 2;}
 std::set<unsigned> unavailable;std::set<std::string> typedCallRefusals;
 for(int i=3;i<argc;i+=2){
  if(std::string(argv[i])!="--entry-load-refusal")return 2;
  std::ifstream input(argv[i+1]);if(!input)return 2;
  std::string line;bool typedWrite=false;
  std::regex refusal("kfunc btf_id ([0-9]+) is not registered as a KOperation");
  std::regex callee("Caller passes invalid args into func#[0-9]+ \\('([^']+)'\\)");
  while(std::getline(input,line)){
   std::smatch match;if(std::regex_search(line,match,refusal))unavailable.insert(std::stoul(match[1]));
   if(line.find("fixed memory cannot erase typed write authority")!=std::string::npos)typedWrite=true;
   if(typedWrite && std::regex_search(line,match,callee))typedCallRefusals.insert(match[1]);
  }
 }
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 3;}
 ebpfos::BTF image(argv[2]);if(!image.data)return 4;
 std::map<unsigned,std::set<std::string>> operations;
 if(auto *table=module->getNamedMetadata("ebpfos.koperation.bindings"))
  for(auto *row:table->operands()) {
   if(row->getNumOperands()!=2)continue;
   auto *name=dyn_cast<MDString>(row->getOperand(0));auto *id=mdconst::dyn_extract<ConstantInt>(row->getOperand(1));
   if(name&&id&&id->getZExtValue())operations[id->getZExtValue()].insert(name->getString().str());
  }
 json::Array functions,failures,dependencies;unsigned descriptors=0;
 for(auto &function:*module) {
  if(function.isDeclaration())continue;
  // A scoped own-body check with anonymous fixed memory does not establish
  // this contract for real typed callers. Keep the actual stock rejection;
  // the component selection propagates it through ordinary compiled calls.
  if(typedCallRefusals.count(function.getName().str()))
   dependencies.push_back(json::Object{{"function",function.getName().str()},{"callee",function.getName().str()},
       {"reason","compiled_typed_call_contract"},{"status","fixed_memory_typed_write_authority"}});
  unsigned internal=0,native=0,unresolved=0,machine=0,helpers=0,loopBranches=0;
  std::set<std::string> callees;
  for(auto &instruction:instructions(function)) {
   auto undefined=component_link::undefinedOperand(instruction);
   if(!undefined.empty())dependencies.push_back(json::Object{{"function",function.getName().str()},
       {"callee",function.getName().str()},{"reason","undefined_executable_operand"},{"status",undefined}});
   auto *call=dyn_cast<CallBase>(&instruction);if(!call)continue;
   if(call->isInlineAsm()) {
    auto *assembly=cast<InlineAsm>(call->getCalledOperand());if(assembly->getAsmString().empty())continue;
    ++machine;unsigned id=ebpfos::koperationFunction(instruction);
    bool marked=call->getFnAttr("ebpfos.koperation.func").isStringAttribute() ||
        call->getFnAttr("ebpfos.koperation.payload").isStringAttribute() ||
        ebpfos::existingKoperationMetadata(instruction,"ebpfos.koperation.func") ||
        ebpfos::existingKoperationMetadata(instruction,"ebpfos.koperation.payload") ||
        ebpfos::existingKoperationMetadata(instruction,"ebpfos.asm.protected-call");
    // Use the producer's existing structural recognizer for stock may_goto.
    // It is a BPF branch, with no native binding. Unknown assembly and any
    // malformed marked descriptor still refuse below.
    auto *branch=dyn_cast<CallBrInst>(call);
    if(!marked && branch && ebpfos::CheckedLoopBackedges::guarded(branch->getDefaultDest())){
     ++loopBranches;continue;
    }
    if(ebpfos::protectedCallTarget(*call)) {
     auto *binding=ebpfos::existingKoperationMetadata(instruction,"ebpfos.asm.protected-call");
     id=mdconst::extract<ConstantInt>(binding->getOperand(1))->getZExtValue();
    }
    auto found=operations.find(id);std::string name;
    if(found!=operations.end()&&found->second.size()==1)name="bpf_ebpfos_kop_"+*found->second.begin();
    auto matches=image.find(BTF_KIND_FUNC,name);
    if(!id||name.empty()||matches.size()!=1||matches[0]!=id)
     failures.push_back(json::Object{{"function",function.getName().str()},{"compiled_id",int64_t(id)},
         {"symbol",name},{"image_id",matches.size()==1?int64_t(matches[0]):0}});
    if(unavailable.count(id))
     dependencies.push_back(json::Object{{"function",function.getName().str()},{"callee",name},
         {"reason","native_entry_instruction_context"},{"status","KOperation_unavailable"}});
    ++descriptors;continue;
   }
   auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
   if(callee) {
    if(callee->isIntrinsic())continue;
    if(!callee->isDeclaration()){
     ++internal;callees.insert(callee->getName().str());
     // Opaque-pointer LLVM linking permits a caller's specialized declaration
     // to resolve to a different physical definition. A static component
     // cannot call that definition with the old register order or convention.
     // Report the caller; do not add an adapter or rewrite its arguments.
     if(call->getFunctionType()!=callee->getFunctionType() ||
        call->getCallingConv()!=callee->getCallingConv() ||
        call->getFnAttr("ebpfos.scalar-tail")!=callee->getFnAttribute("ebpfos.scalar-tail")) {
      ++unresolved;
      dependencies.push_back(json::Object{{"function",function.getName().str()},
          {"callee",callee->getName().str()},{"reason","compiled_call_abi"},
          {"status",call->getFunctionType()!=callee->getFunctionType()?
              "physical_prototype":call->getCallingConv()!=callee->getCallingConv()?
              "calling_convention":"packet_transport"}});
     }
    }
    else if(callee->getSection()==".ksyms") {
     ++native;
     // A registered checked-dispatch ABI proves the call's types, not that
     // every valid Linux callback is present in its runtime target catalog.
     // Real sched_cgroup_fork reached its failure trap under BusyBox. Keep
     // this unresolved target-set obligation outside a published component;
     // retain the guard and propagate the caller's ordinary closure refusal.
     auto name=callee->getName();
     if(name.starts_with("__ebpfos_checked_destructive_status_p") ||
        name.starts_with("__ebpfos_checked_status_p") ||
        name.starts_with("__ebpfos_checked_p")) {
      ++unresolved;
      dependencies.push_back(json::Object{{"function",function.getName().str()},
          {"callee",name.str()},{"reason","native_dispatch_target_set"},
          {"status","runtime_targets_unestablished"}});
     }
    }
    else {++unresolved;dependencies.push_back(json::Object{{"function",function.getName().str()},{"callee",callee->getName().str()},{"reason","missing_compiled_body"}});}
   } else if(auto *cast=dyn_cast<ConstantExpr>(call->getCalledOperand());cast&&cast->getOpcode()==Instruction::IntToPtr&&isa<ConstantInt>(cast->getOperand(0)))++helpers;
   else {++unresolved;dependencies.push_back(json::Object{{"function",function.getName().str()},{"callee",""},{"reason","unresolved_indirect_call"}});}
  }
  json::Array targets;for(auto &name:callees)targets.push_back(name);
  functions.push_back(json::Object{{"function",function.getName().str()},{"arguments",int(function.arg_size())},
      {"internal_direct_calls",internal},{"native_direct_calls",native},{"machine_calls",machine},
      {"helper_calls",helpers},{"unresolved_calls",unresolved},
      {"checked_loop_branches",loopBranches},{"internal_callees",std::move(targets)}});
 }
 bool failed=!failures.empty()||!dependencies.empty();
 outs()<<json::Value(json::Object{{"functions",std::move(functions)},{"descriptor_calls",descriptors},
     {"binding_failures",std::move(failures)},{"dependency_failures",std::move(dependencies)},{"source_modified",false}})<<'\n';
 return failed?5:0;
}
