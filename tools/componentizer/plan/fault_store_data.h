// SPDX-License-Identifier: GPL-2.0-only
#pragma once
namespace koperation_data {
inline void emitFaultStoreData(StringRef directory) {
  std::string header=banner();
  for (unsigned width:{8U,16U,32U,64U}) {
    std::string part=width==8?"%dil":width==16?"%di":width==32?"%edi":"%rdi";
    std::string suffix=width==8?"b":width==16?"w":width==32?"l":"q";
    auto setup=nativeBytes("movl $1,%ecx");
    auto instruction=encode("mov"+suffix+" "+part+",(%rsi)");
    if (instruction.size()!=1 || instruction[0].opcode!="MOV"+std::to_string(width)+"mr")
      report_fatal_error("fault-store recipe must contain one matching MOV");
    auto bytes=setup;
    bytes.append(instruction[0].bytes.begin(),instruction[0].bytes.end());
    auto success=nativeBytes("movl $0,%ecx");
    bytes.append(success.begin(),success.end());
    unsigned fixup=bytes.size();
    auto output=nativeBytes("movl %ecx,(%rdx)\nmovl $0,%eax");
    bytes.append(output.begin(),output.end());
    std::string name="EBPFOS_FAULT_STORE"+std::to_string(width);
    header+="#define "+name+"_NATIVE { "+cBytes(bytes)+" }\n";
    header+="#define "+name+"_INSN "+std::to_string(setup.size())+"\n";
    header+="#define "+name+"_FIXUP "+std::to_string(fixup)+"\n";
    for (unsigned type:{1U,3U}) {
      std::string semantics="fault-store"+std::to_string(width)+"-typed-v1:single-MOVmr;";
      semantics+="Linux-exception-data="+std::to_string(type)+";typed-destination-footprint="+std::to_string(width/8)+";";
      semantics+="store-low-register-bits-on-success;u64=0;*u32-status=0-on-success-or-1-on-fault;source-registers-and-flags-preserved";
      header+="#define "+name+"_SHA256_"+std::to_string(type)+" { "+cBytes(digest(semantics))+" }\n";
    }
  }
  write(directory,"koperation_fault_store.generated.h",header);
}
} // namespace koperation_data
