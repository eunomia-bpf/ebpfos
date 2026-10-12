// SPDX-License-Identifier: GPL-2.0-only
#pragma once
namespace koperation_data {
inline void emitUd2TerminalData(StringRef directory) {
  auto instruction=encode("ud2");
  if (instruction.size()!=1 || instruction[0].opcode!="TRAP" ||
      instruction[0].bytes.size()!=2 || instruction[0].bytes[0]!=0x0f ||
      instruction[0].bytes[1]!=0x0b)
    report_fatal_error("terminal UD2 recipe must contain exactly 0f 0b");
  StringRef semantics="ud2-terminal-v1:single-UD2;vector=6;error-code=0;"
      "proof=scalar-vector-marker-with-existing-KF_NORETURN;"
      "original-unreachable;no-source-bug-recovery-alternative-records;"
      "hardware-entry-and-compiled-Linux-handler-remain-dependencies";
  write(directory,"koperation_ud2_terminal.generated.h",banner()+
      "#define EBPFOS_UD2_TERMINAL_NATIVE { "+cBytes(instruction[0].bytes)+" }\n"+
      "#define EBPFOS_UD2_TERMINAL_SHA256 { "+cBytes(digest(semantics))+" }\n");
}
} // namespace koperation_data
