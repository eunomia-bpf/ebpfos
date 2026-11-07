// SPDX-License-Identifier: GPL-2.0-only
#pragma once
namespace koperation_data {
inline void emitUserWindowData(StringRef directory) {
  std::string header=banner();
  for (auto opcode:{StringRef("STAC"),StringRef("CLAC")}) {
    auto encoded=encode(opcode.lower());
    if (encoded.size()!=1 || encoded.front().opcode!=opcode)
      report_fatal_error("user window requires one decoded AC instruction");

    header+="#define EBPFOS_USER_"+opcode.str()+"_INSN { "+cBytes(encoded.front().bytes)+" }\n";
  }
  write(directory,"koperation_user_window.generated.h",header);
}
} // namespace koperation_data
