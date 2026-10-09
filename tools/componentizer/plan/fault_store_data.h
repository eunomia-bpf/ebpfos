// SPDX-License-Identifier: GPL-2.0-only
#pragma once
namespace koperation_data {
inline void emitFaultStoreData(StringRef directory) {
  std::string header=banner();
  for (bool streaming:{false,true}) for (unsigned width:{8U,16U,32U,64U}) {
    if (streaming && width<32) continue;
    std::string part=width==8?"%dil":width==16?"%di":width==32?"%edi":"%rdi";
    std::string suffix=width==8?"b":width==16?"w":width==32?"l":"q";
    auto setup=nativeBytes("movl $1,%ecx");
    auto instruction=encode((streaming?"movnti":"mov"+suffix)+" "+part+",(%rsi)");
    std::string opcode=streaming?(width==32?"MOVNTImr":"MOVNTI_64mr"):"MOV"+std::to_string(width)+"mr";
    if (instruction.size()!=1 || instruction[0].opcode!=opcode)
      report_fatal_error("fault-store recipe must contain one matching MOV");
    auto bytes=setup;
    bytes.append(instruction[0].bytes.begin(),instruction[0].bytes.end());
    auto success=nativeBytes("movl $0,%ecx");
    bytes.append(success.begin(),success.end());
    unsigned fixup=bytes.size();
    auto output=nativeBytes("movl %ecx,(%rdx)\nmovl $0,%eax");
    bytes.append(output.begin(),output.end());
    std::string family=streaming?"NTSTORE":"STORE";
    std::string name="EBPFOS_FAULT_"+family+std::to_string(width);
    header+="#define "+name+"_NATIVE { "+cBytes(bytes)+" }\n";
    header+="#define "+name+"_INSN "+std::to_string(setup.size())+"\n";
    header+="#define "+name+"_FIXUP "+std::to_string(fixup)+"\n";
    for (unsigned type:{1U,3U}) {
      std::string semantics=(streaming?"fault-ntstore":"fault-store")+std::to_string(width)+
          "-typed-v1:single-"+(streaming?opcode:std::string("MOVmr"))+";";
      if (streaming) semantics+="non-temporal-write;ordering-requires-source-fence;";
      semantics+="Linux-exception-data="+std::to_string(type)+";typed-destination-footprint="+std::to_string(width/8)+";";
      semantics+="store-low-register-bits-on-success;u64=0;*u32-status=0-on-success-or-1-on-fault;source-registers-and-flags-preserved";
      header+="#define "+name+"_SHA256_"+std::to_string(type)+" { "+cBytes(digest(semantics))+" }\n";
    }
  }
  write(directory,"koperation_fault_store.generated.h",header);
  auto fence=encode("sfence");
  if (fence.size()!=1 || fence[0].opcode!="SFENCE") report_fatal_error("store fence must be one SFENCE");
  std::string semantics="sfence-v1:single-SFENCE;orders-prior-stores-before-later-stores;source-registers-and-flags-preserved;u64=0";
  write(directory,"koperation_sfence.generated.h",banner()+
      "#define EBPFOS_SFENCE_NATIVE { "+cBytes(nativeBytes("sfence\nmovl $0,%eax"))+" }\n"+
      "#define EBPFOS_SFENCE_SHA256 { "+cBytes(digest(semantics))+" }\n");
}
} // namespace koperation_data
