// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_inline_constraints.h"
#include "koperation_result.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/JSON.h"
#include <atomic>
#include <cstdlib>
#include <thread>
#include <tuple>

namespace asm_lifter {
// Count MC opcodes at every source site, including instructions whose effect
// semantics are not yet supported. Parser failures remain explicit rows.
inline json::Object inlineInstructionInventory(Module &module) {
  struct Count {unsigned sites=0,instructions=0;std::set<std::string> functions;};
  struct Form {unsigned sites=0;std::map<std::string,unsigned> functions;};
  using SourceForm=std::tuple<std::string,std::string,std::string,std::string>;
  std::map<SourceForm,Form> sourceForms;
  struct Expansion {std::string text;bool decoded=false;std::vector<std::string> opcodes;};
  std::vector<Expansion> expansions;
  std::map<std::string,size_t> expansionIndex;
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
    InlineBindings binding;std::string text,failure;
    if (!binding.bind(*call,*assembly)) failure=binding.failure;
    else if (!expand(assembly->getAsmString(),binding.operands,text,true)) failure="template expansion required";
    auto &form=sourceForms[{assembly->getAsmString(),assembly->getConstraintString(),text,failure}];
    ++form.sites;++form.functions[function.getName().str()];
    if (failure.empty()) {
      auto [where,added]=expansionIndex.try_emplace(text,expansions.size());
      if (added)expansions.push_back({text});
    }
  }
  // Bind source operands while reading LLVM IR, then decode each distinct
  // expansion once. Independent MC contexts can run on all requested cores.
  unsigned workers=std::max(1U,std::thread::hardware_concurrency());
  if (const char *requested=std::getenv("JOBS"))
    if (unsigned jobs=std::strtoul(requested,nullptr,10))workers=jobs;
  workers=std::min(size_t(workers),expansions.size());
  std::atomic<size_t> next{0};std::vector<std::thread> threads;
  for (unsigned worker=0;worker<workers;++worker)threads.emplace_back([&] {
    for (size_t index;(index=next.fetch_add(1))<expansions.size();) {
      auto &entry=expansions[index];
      if (entry.text.empty()) {entry.decoded=true;continue;}
      SmallVector<MCInst> stream;std::unique_ptr<MCRegisterInfo> registers;std::unique_ptr<MCInstrInfo> info;
      entry.decoded=parse(entry.text,stream,registers,info);
      if (entry.decoded)for (const auto &inst:stream)
        entry.opcodes.push_back(info->getName(inst.getOpcode()).str());
    }
  });
  for (auto &thread:threads)thread.join();
  using Template=std::tuple<std::string,std::string,std::vector<std::string>,std::string>;
  std::map<Template,Form> templates;
  for (auto &[source,form]:sourceForms) {
    const auto &[assembly,constraints,text,sourceFailure]=source;
    std::string failure=sourceFailure;std::vector<std::string> instructions;
    if (failure.empty()) {
      auto &entry=expansions[expansionIndex.at(text)];
      if (!entry.decoded)failure="MC parse failed";
      else {decoded+=form.sites;instructions=entry.opcodes;}
    }
    auto &templ=templates[{assembly,constraints,instructions,failure}];
    templ.sites+=form.sites;
    for (auto &[name,count]:form.functions)templ.functions[name]+=count;
    if (!failure.empty()) {
      failures[failure]+=form.sites;
      std::string key=failure+"\n"+constraints+"\n"+assembly;
      auto [row,added]=failureForms.try_emplace(key,json::Object{{"reason",failure},{"asm",assembly},
          {"constraints",constraints},{"first_function",form.functions.begin()->first},{"sites",0}});
      row->second["sites"]=row->second.getInteger("sites").value_or(0)+form.sites;
      continue;
    }
    std::set<std::string> seenOpcodes,seenFamilies;
    for (const auto &opcode:instructions) {
      unsigned end=0;while (end<opcode.size() && std::isalpha(static_cast<unsigned char>(opcode[end]))) ++end;
      std::string family=opcode.substr(0,end);
      opcodes[opcode].instructions+=form.sites;families[family].instructions+=form.sites;
      seenOpcodes.insert(opcode);seenFamilies.insert(family);
    }
    for (auto &name:seenOpcodes) {
      opcodes[name].sites+=form.sites;
      for (auto &[function,count]:form.functions)opcodes[name].functions.insert(function);
    }
    for (auto &name:seenFamilies) {
      families[name].sites+=form.sites;
      for (auto &[function,count]:form.functions)families[name].functions.insert(function);
    }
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
  json::Array templateRows;
  for (auto &[key,form]:templates) {
    const auto &[assembly,constraints,instructions,failure]=key;
    json::Array names,codes;json::Object functionSites;
    for (auto &[name,count]:form.functions) {names.push_back(name);functionSites[name]=count;}
    for (auto &opcode:instructions)codes.push_back(opcode);
    templateRows.push_back(json::Object{{"asm",assembly},{"constraints",constraints},
      {"opcodes",std::move(codes)},{"status",failure.empty()?"decoded":failure},
      {"sites",form.sites},{"function_names",std::move(names)},
      {"function_sites",std::move(functionSites)}});
  }
  return json::Object{{"inline_sites",sites},{"decoded_sites",decoded},{"bound_koperations",boundOperations},{"failures",std::move(rejected)},
      {"functions_with_inline_asm",owners.size()},{"functions_with_nonempty_inline_asm",nonemptyOwners.size()},
      {"function_names_with_nonempty_inline_asm",std::move(nonemptyNames)},
      {"failure_forms",std::move(forms)},
      {"templates",std::move(templateRows)},{"unique_expansions",expansions.size()},
      {"decode_workers",workers},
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
