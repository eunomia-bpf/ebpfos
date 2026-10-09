// SPDX-License-Identifier: GPL-2.0-only
#pragma once
namespace koperation_data {
inline void emitRdmsrData(StringRef directory) {
  auto setup=nativeBytes("movl %edi,%ecx\nmovl $0,%r8d");
  auto instruction=encode("rdmsr");
  if (instruction.size()!=1 || instruction[0].opcode!="RDMSR")
    report_fatal_error("RDMSR recipe must contain one RDMSR");
  SmallVector<uint8_t> bytes=setup;
  bytes.append(instruction[0].bytes.begin(),instruction[0].bytes.end());
  unsigned fixup=bytes.size();
  auto output=nativeBytes("shlq $32,%rdx\norq %rdx,%rax\nmovl %r8d,(%rsi)");
  bytes.append(output.begin(),output.end());
  std::string semantics="rdmsr-safe-v1:single-RDMSR;ECX=u32-index;";
  semantics+="Linux-EX_TYPE_RDMSR_SAFE;u64=EDX:EAX-on-success-or-zero-on-fault;";
  semantics+="*typed-u32-status=0-on-success-or-minus-EIO-on-fault;source-flags-preserved";
  write(directory,"koperation_rdmsr.generated.h",banner()+
      "#define EBPFOS_RDMSR_NATIVE { "+cBytes(bytes)+" }\n"+
      "#define EBPFOS_RDMSR_INSN "+std::to_string(setup.size())+"\n"+
      "#define EBPFOS_RDMSR_FIXUP "+std::to_string(fixup)+"\n"+
      "#define EBPFOS_RDMSR_SHA256 { "+cBytes(digest(semantics))+" }\n");
}
} // namespace koperation_data
