// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <tuple>
namespace koperation_data {
inline void emitFaultRepData(StringRef directory) {
  std::string header=banner();
  for (auto [name,opcode]:{
      std::tuple<StringRef,StringRef>{"MOVSB","rep movsb"},
      {"MOVSQ","rep movsq"}}) {
    auto move=encode(opcode);
    if (move.size()!=1 || move.front().opcode!=name)
      report_fatal_error("REP recipe must contain one decoded MOVS instruction");
    const auto &bytes=move.front().bytes;
    header+="#define EBPFOS_FAULT_REP_"+name.str()+"_NATIVE { "+cBytes(bytes)+" }\n";
    header+="#define EBPFOS_FAULT_REP_"+name.str()+"_INSN 0\n";
    header+="#define EBPFOS_FAULT_REP_"+name.str()+"_FIXUP "+std::to_string(bytes.size())+"\n";

  }
  write(directory,"koperation_fault_rep.generated.h",header);
}
} // namespace koperation_data
