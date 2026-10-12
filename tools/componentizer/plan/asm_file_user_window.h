// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_sections.h"
#include "asm_user_window_opcode.h"
#include <map>
#include <vector>

namespace asm_lifter {
// Source-machine CFG check only. The stock verifier still checks the actual
// acquired token and its release after ordinary instruction lowering.
template <typename Instruction>
inline bool analyzeFileUserWindows(ArrayRef<Instruction> instructions,
    const ObjectDecoder &decoder, bool &present, unsigned &failed,
    std::string &error) {
  present=false;
  if (instructions.empty()) return true;
  bool hasTransition=false;
  for (const auto &item:instructions) {
    StringRef opcode=decoder.opcodes->getName(item.inst.getOpcode());
    hasTransition|=opcode=="STAC" || opcode=="CLAC";
  }
  if (!hasTransition) return true;
  present=true; // Allocate valid bindings/storage even before dead CFG pruning.
  std::map<uint64_t,unsigned> indices;
  for (unsigned i=0;i<instructions.size();++i) indices[instructions[i].offset]=i;
  std::vector<int> incoming(instructions.size(),-1);
  std::vector<unsigned> work{0};
  incoming[0]=0; // This source function owns no incoming AC window.
  auto reject=[&](unsigned index,const char *why) {
    failed=index;error=why;return false;
  };
  while (!work.empty()) {
    unsigned index=work.back();work.pop_back();
    const auto &item=instructions[index];
    const auto &desc=decoder.opcodes->get(item.inst.getOpcode());
    StringRef opcode=decoder.opcodes->getName(item.inst.getOpcode());
    int open=incoming[index];
    if (opcode=="STAC" || opcode=="CLAC") {
      // MC can discard ignored prefix flags. STAC/CLAC themselves are exactly
      // three bytes (0f 01 cb/ca); a longer decoded instruction is not exact.
      if (!exactUserWindowTransition(item))
        return reject(index,"user-window transition must be an exact unprefixed instruction");
      if (opcode=="STAC") {
        if (open) return reject(index,"nested source user-access window");
        open=1;
      } else {
        if (!open) return reject(index,"source CLAC has no matching STAC");
        open=0;
      }
    }
    // C's register ABI does not promise to preserve AC. Instruction KOps
    // created later (including faulting MOV) are not source CALLs.
    if (desc.isCall() && open)
      return reject(index,"source CALL inside a user-access window");
    if (desc.isReturn()) {
      if (open) return reject(index,"source return leaves a user-access window open");
      continue;
    }
    std::vector<uint64_t> successors;
    if (item.recovery) successors.push_back(*item.recovery);
    if (desc.isBranch()) {
      if (!item.branch) {
        if (open) return reject(index,"source tail transfer leaves a user-access window open");
      } else successors.push_back(*item.branch);
    }
    if (!desc.isBranch() || desc.isConditionalBranch()) {
      if (item.rangeEnd || index+1>=instructions.size())
        return reject(index,"source user-window CFG falls outside its decoded extent");
      successors.push_back(instructions[index+1].offset);
    }
    for (uint64_t offset:successors) {
      auto found=indices.find(offset);
      if (found==indices.end())
        return reject(index,"source user-window successor is not an instruction boundary");
      unsigned next=found->second;
      if (incoming[next]!=-1 && incoming[next]!=open)
        return reject(next,"inconsistent source user-window state at CFG join");
      if (incoming[next]==-1) {incoming[next]=open;work.push_back(next);}
    }
  }
  return true;
}
} // namespace asm_lifter
