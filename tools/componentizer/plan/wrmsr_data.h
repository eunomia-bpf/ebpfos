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



  write(directory,"koperation_wrmsr.generated.h",banner()+
      "#define EBPFOS_WRMSR_NATIVE { "+cBytes(bytes)+" }\n"+
      "#define EBPFOS_WRMSR_INSN "+std::to_string(setup.size())+"\n"+
      "#define EBPFOS_WRMSR_FIXUP "+std::to_string(fixup)+"\n");

  // Split the scalar input with MOVs through a balanced private stack slot.
  // SHR would change the source arithmetic flags before the faulting opcode.
  auto uncheckedSetup=nativeBytes(
      "movl %edi,%ecx\npushq %rsi\nmovl (%rsp),%eax\nmovl 4(%rsp),%edx\n"
      "leaq 8(%rsp),%rsp\nmovl $1,%r8d");
  SmallVector<uint8_t> unchecked=uncheckedSetup;
  unchecked.append(instruction[0].bytes.begin(),instruction[0].bytes.end());
  auto success=nativeBytes("movl $0,%r8d");
  unchecked.append(success.begin(),success.end());
  unsigned uncheckedFixup=unchecked.size();
  unchecked.append(output.begin(),output.end());





  write(directory,"koperation_wrmsr_unchecked.generated.h",banner()+
      "#define EBPFOS_WRMSR_UNCHECKED_NATIVE { "+cBytes(unchecked)+" }\n"+
      "#define EBPFOS_WRMSR_UNCHECKED_INSN "+std::to_string(uncheckedSetup.size())+"\n"+
      "#define EBPFOS_WRMSR_UNCHECKED_FIXUP "+std::to_string(uncheckedFixup)+"\n");
}
} // namespace koperation_data
