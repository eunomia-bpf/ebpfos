// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <tuple>
namespace koperation_data {
inline void emitFaultRepData(StringRef directory) {
  std::string header=banner();
  for (auto [name,opcode,width]:{
      std::tuple<StringRef,StringRef,unsigned>{"MOVSB","rep movsb",1},
      {"MOVSQ","rep movsq",8}}) {
    auto move=encode(opcode);
    if (move.size()!=1 || move.front().opcode!=name)
      report_fatal_error("REP recipe must contain one decoded MOVS instruction");
    const auto &bytes=move.front().bytes;
    header+="#define EBPFOS_FAULT_REP_"+name.str()+"_NATIVE { "+cBytes(bytes)+" }\n";
    header+="#define EBPFOS_FAULT_REP_"+name.str()+"_INSN 0\n";
    header+="#define EBPFOS_FAULT_REP_"+name.str()+"_FIXUP "+std::to_string(bytes.size())+"\n";
    for (unsigned type:{3U,14U}) {
      std::string semantics="fault-rep-movs-fixed-v3:"+name.str()+";DF=0;";
      semantics+="r1=destination;r2=source;r4=element-count;native=one-REP-opcode;";
      semantics+="both-typed-footprints=nonwrapping-count*"+std::to_string(width)+";";
      semantics+="r4=remaining-elements;r0-r3-r5-forgotten;source-flags-preserved;";
      semantics+="Linux-exception-type="+std::to_string(type);
      header+="#define EBPFOS_FAULT_REP_"+name.str()+"_SHA256_"+std::to_string(type)+
          " { "+cBytes(digest(semantics))+" }\n";
    }
  }
  write(directory,"koperation_fault_rep.generated.h",header);
}
} // namespace koperation_data
