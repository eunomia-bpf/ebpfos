// SPDX-License-Identifier: GPL-2.0-only
#pragma once

namespace koperation_data {
// Typed proof services require a readable scalar source and writable status.
// Linux's original exception handler supplies the emitted MOV's recovery.
inline void emitFaultLoadData(StringRef directory) {
  std::string header=banner();
  for (unsigned width:{8U,16U,32U,64U}) {
    std::string suffix=width==8?"b":width==16?"w":width==32?"l":"q";
    std::string destination=width==8?"%al":width==16?"%ax":width==32?"%eax":"%rax";
    auto setup=nativeBytes("movq %rsi,%rdi\nmovq %rdx,%rsi\nmovl $0,%eax\nmovl $1,%edx");
    auto instruction=encode("mov"+suffix+" (%rdi),"+destination);
    if (instruction.size()!=1 || instruction[0].opcode!="MOV"+std::to_string(width)+"rm")
      report_fatal_error("fault-load recipe must contain one matching MOV");
    auto success=nativeBytes("movl $0,%edx");
    SmallVector<uint8_t> bytes=setup;
    bytes.append(instruction[0].bytes.begin(),instruction[0].bytes.end());
    bytes.append(success.begin(),success.end());
    unsigned fixup=bytes.size();
    auto output=nativeBytes("movl %edx,(%rsi)");
    bytes.append(output.begin(),output.end());
    std::string name="EBPFOS_FAULT_MOV"+std::to_string(width);

    header+="#define "+name+"_NATIVE { "+cBytes(bytes)+" }\n";
    header+="#define "+name+"_INSN "+std::to_string(setup.size())+"\n";
    header+="#define "+name+"_FIXUP "+std::to_string(fixup)+"\n";
    if (width==64) {
      auto setup=nativeBytes("movq %rsi,%rdi\nmovq %rdx,%rsi");
      SmallVector<uint8_t> bytes=setup;
      auto move=encode("movq (%rdi),%rax");
      bytes.append(move[0].bytes.begin(),move[0].bytes.end());
      unsigned fixup=bytes.size();
      auto status=nativeBytes("movl $0,%edx\nmovl %edx,(%rsi)");
      bytes.append(status.begin(),status.end());



      header+="#define "+name+"_ZEROPAD_NATIVE { "+cBytes(bytes)+" }\n";
      header+="#define "+name+"_ZEROPAD_INSN "+std::to_string(setup.size())+"\n";
      header+="#define "+name+"_ZEROPAD_FIXUP "+std::to_string(fixup)+"\n";
    }
  }
  for (unsigned destination:{16U,32U,64U}) for (unsigned source:{8U,16U}) {
    if (source>=destination) continue;
    std::string opcode="MOVZX"+std::to_string(destination)+"rm"+std::to_string(source);
    std::string spelling="movz"+std::string(source==8?"b":"w")+
        (destination==16?"w":destination==32?"l":"q");
    std::string part=destination==16?"%ax":destination==32?"%eax":"%rax";
    auto setup=nativeBytes("movq %rsi,%rdi\nmovq %rdx,%rsi\nmovl $0,%eax\nmovl $1,%edx");
    auto instruction=encode(spelling+" (%rdi),"+part);
    if (instruction.size()!=1 || instruction[0].opcode!=opcode)
      report_fatal_error("fault-load recipe must contain one matching MOVZX");
    SmallVector<uint8_t> bytes=setup;
    bytes.append(instruction[0].bytes.begin(),instruction[0].bytes.end());
    auto success=nativeBytes("movl $0,%edx");bytes.append(success.begin(),success.end());
    unsigned fixup=bytes.size();
    auto output=nativeBytes("movl %edx,(%rsi)");bytes.append(output.begin(),output.end());
    std::string name="EBPFOS_FAULT_"+opcode;

    header+="#define "+name+"_NATIVE { "+cBytes(bytes)+" }\n";
    header+="#define "+name+"_INSN "+std::to_string(setup.size())+"\n";
    header+="#define "+name+"_FIXUP "+std::to_string(fixup)+"\n";
  }
  write(directory,"koperation_fault_load.generated.h",header);
  auto hint=encode("prefetcht0 (%rdi)");
  if (hint.size()!=1 || hint[0].opcode!="PREFETCHT0")
    report_fatal_error("protected prefetch recipe must contain one PREFETCHT0");



  write(directory,"koperation_fault_prefetch.generated.h",banner()+
      "#define EBPFOS_FAULT_PREFETCHT0_NATIVE { "+cBytes(nativeBytes("prefetcht0 (%rdi)\nmovl $0,%eax"))+" }\n"+
      "#define EBPFOS_FAULT_PREFETCHT0_FIXUP "+std::to_string(hint[0].bytes.size())+"\n");
}
} // namespace koperation_data
