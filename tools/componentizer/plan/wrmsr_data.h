// SPDX-License-Identifier: GPL-2.0-only
#pragma once
namespace koperation_data {
inline void emitWrmsrData(StringRef directory) {
  auto setup=nativeBytes("movl %edi,%ecx\nmovl %esi,%eax\nshrq $32,%rsi\nmovl %esi,%edx\nmovl $0,%r8d");
  auto instruction=encode("wrmsr");
  if (instruction.size()!=1 || instruction[0].opcode!="WRMSR")
    report_fatal_error("WRMSR recipe must contain one WRMSR");
  SmallVector<uint8_t> bytes=setup;
  bytes.append(instruction[0].bytes.begin(),instruction[0].bytes.end());
  unsigned fixup=bytes.size();
  auto output=nativeBytes("movl %r8d,%eax");
  bytes.append(output.begin(),output.end());
  std::string semantics="wrmsr-safe-v1:single-WRMSR;ECX=u32-index;EDX:EAX=u64-value;";
  semantics+="Linux-EX_TYPE_WRMSR_SAFE;u32-status=0-on-success-or-minus-EIO-on-fault;";
  semantics+="source-registers-and-flags-preserved-except-encoded-error-on-fault";
  write(directory,"koperation_wrmsr.generated.h",banner()+
      "#define EBPFOS_WRMSR_NATIVE { "+cBytes(bytes)+" }\n"+
      "#define EBPFOS_WRMSR_INSN "+std::to_string(setup.size())+"\n"+
      "#define EBPFOS_WRMSR_FIXUP "+std::to_string(fixup)+"\n"+
      "#define EBPFOS_WRMSR_SHA256 { "+cBytes(digest(semantics))+" }\n");
}
} // namespace koperation_data
