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



  write(directory,"koperation_rdmsr.generated.h",banner()+
      "#define EBPFOS_RDMSR_NATIVE { "+cBytes(bytes)+" }\n"+
      "#define EBPFOS_RDMSR_INSN "+std::to_string(setup.size())+"\n"+
      "#define EBPFOS_RDMSR_FIXUP "+std::to_string(fixup)+"\n");

  // Type 9 retains Linux's shared once-warning and original stack handler.
  // A private status distinguishes the fault edge without assigning a source
  // error register. MOV and balanced stack packing preserve arithmetic flags.
  auto uncheckedSetup=nativeBytes("movl %edi,%ecx\nmovl $1,%r8d");
  SmallVector<uint8_t> unchecked=uncheckedSetup;
  unchecked.append(instruction[0].bytes.begin(),instruction[0].bytes.end());
  auto success=nativeBytes("movl $0,%r8d");
  unchecked.append(success.begin(),success.end());
  unsigned uncheckedFixup=unchecked.size();
  auto uncheckedOutput=nativeBytes(
      "pushq %rax\nmovl %edx,4(%rsp)\npopq %rax\nmovl %r8d,(%rsi)");
  unchecked.append(uncheckedOutput.begin(),uncheckedOutput.end());





  write(directory,"koperation_rdmsr_unchecked.generated.h",banner()+
      "#define EBPFOS_RDMSR_UNCHECKED_NATIVE { "+cBytes(unchecked)+" }\n"+
      "#define EBPFOS_RDMSR_UNCHECKED_INSN "+std::to_string(uncheckedSetup.size())+"\n"+
      "#define EBPFOS_RDMSR_UNCHECKED_FIXUP "+std::to_string(uncheckedFixup)+"\n");
}
} // namespace koperation_data
