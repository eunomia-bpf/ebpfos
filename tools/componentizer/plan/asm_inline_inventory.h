// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_inline_constraints.h"
#include "koperation_result.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/JSON.h"

namespace asm_lifter {
// Count MC opcodes at every source site, including instructions whose effect
// semantics are not yet supported. Parser failures remain explicit rows.
inline json::Object inlineInstructionInventory(Module &module) {
  struct Count {unsigned sites=0,instructions=0;std::set<std::string> functions;};
  std::map<std::string,Count> opcodes,families;
  std::map<std::string,unsigned> failures;
  std::map<std::string,json::Object> failureForms;
  std::set<std::string> owners,nonemptyOwners;
  unsigned sites=0,decoded=0,boundOperations=0;
  for (auto &function:module) for (auto &instruction:instructions(function)) {
    auto *call=dyn_cast<CallBase>(&instruction);if (!call) continue;
    auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand());if (!assembly) continue;
    if (ebpfos::koperationFunction(*call)) {++boundOperations;continue;}
    ++sites;
    owners.insert(function.getName().str());
    if (!assembly->getAsmString().empty()) nonemptyOwners.insert(function.getName().str());
    auto reject=[&](StringRef reason) {
      ++failures[reason.str()];
      std::string key=reason.str()+"\n"+assembly->getConstraintString()+"\n"+assembly->getAsmString();
      auto [row,added]=failureForms.try_emplace(key,json::Object{{"reason",reason.str()},{"asm",assembly->getAsmString()},
          {"constraints",assembly->getConstraintString()},{"first_function",function.getName()},{"sites",0}});
      row->second["sites"]=row->second.getInteger("sites").value_or(0)+1;
    };
    InlineBindings binding;std::string text;
    if (!binding.bind(*call,*assembly)) {reject(binding.failure);continue;}
    if (!expand(assembly->getAsmString(),binding.operands,text,true)) {reject("template expansion required");continue;}
    if (text.empty()) {++decoded;continue;}
    SmallVector<MCInst> stream;std::unique_ptr<MCRegisterInfo> registers;std::unique_ptr<MCInstrInfo> info;
    if (!parse(text,stream,registers,info)) {reject("MC parse failed");continue;}
    ++decoded;std::set<std::string> seenOpcodes,seenFamilies;
    for (const auto &inst:stream) {
      std::string opcode=info->getName(inst.getOpcode()).str();
      unsigned end=0;while (end<opcode.size() && std::isalpha(static_cast<unsigned char>(opcode[end]))) ++end;
      std::string family=opcode.substr(0,end);
      ++opcodes[opcode].instructions;++families[family].instructions;
      seenOpcodes.insert(opcode);seenFamilies.insert(family);
    }
    for (auto &name:seenOpcodes) {++opcodes[name].sites;opcodes[name].functions.insert(function.getName().str());}
    for (auto &name:seenFamilies) {++families[name].sites;families[name].functions.insert(function.getName().str());}
  }
  auto rows=[](const std::map<std::string,Count> &counts) {
    json::Array result;
    for (auto &[name,count]:counts) {
      json::Array owners;for (const auto &owner:count.functions) owners.push_back(owner);
      result.push_back(json::Object{{"opcode",name},{"sites",count.sites},
          {"instructions",count.instructions},{"functions",count.functions.size()},
          {"function_names",std::move(owners)}});
    }
    return result;
  };
  json::Object rejected;for (auto &[reason,count]:failures) rejected[reason]=count;
  json::Array forms;for (auto &[key,row]:failureForms) forms.push_back(std::move(row));
  json::Array nonemptyNames;
  for (const auto &name:nonemptyOwners) nonemptyNames.push_back(name);
  return json::Object{{"inline_sites",sites},{"decoded_sites",decoded},{"bound_koperations",boundOperations},{"failures",std::move(rejected)},
      {"functions_with_inline_asm",owners.size()},{"functions_with_nonempty_inline_asm",nonemptyOwners.size()},
      {"function_names_with_nonempty_inline_asm",std::move(nonemptyNames)},
      {"failure_forms",std::move(forms)},
      {"opcodes",rows(opcodes)},{"families",rows(families)}};
}
struct InlineMCInventory:PassInfoMixin<InlineMCInventory> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *path=std::getenv("P_X86_INLINE_MC_REPORT");
    if (!path) report_fatal_error("P_X86_INLINE_MC_REPORT is required");
    std::error_code error;raw_fd_ostream output(path,error);
    if (error) report_fatal_error("cannot open inline MC report");
    output<<formatv("{0:2}\n",json::Value(inlineInstructionInventory(module)));
    return PreservedAnalyses::all();
  }
};
} // namespace asm_lifter
