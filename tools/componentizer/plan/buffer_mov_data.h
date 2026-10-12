// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_object_assembler.h"
namespace koperation_data {
inline void emitBufferMovData(StringRef directory) {
  std::string header=banner();
  for (unsigned bits:{8,16,32,64})for (unsigned mode:{0,1,2}) {
    bool store=mode==2,seed=mode==1;
    std::string name=std::string(store?"buffer_store":"buffer_fault_load")+
        std::to_string(bits)+(seed?"_address_seed":"");
    std::string part=bits==8?"b":bits==16?"w":bits==32?"l":"q";
    std::string reg=bits==8?"%al":bits==16?"%ax":bits==32?"%eax":"%rax";
    std::string text=".text\npushfq\n";
    if (!store)text+="movl $0,%eax\nmovl $1,%r8d\n";
    text+="cmpq %rsi,%rdx\nja __invalid\nsubq %rdx,%rsi\ncmpq $"+
        std::to_string(bits/8)+",%rsi\njb __invalid\nlfence\nleaq (%rdi,%rdx),%rdi\n";
    if (store)text+="movq %rcx,%rax\n";
    else if (seed)text+="movq %rdi,%rax\n";
    text+="__instruction:\nmov"+part+(store?" "+reg+",(%rdi)\n":" (%rdi),"+reg+"\n");
    if (store)text+="popfq\nmovl $0,%eax\njmp __end\n__invalid: popfq\nmovq $-1,%rax\n";
    else text+="movl $0,%r8d\n__invalid:\n__fixup:\nmovl %r8d,(%rcx)\npopfq\n";
    text+="__end:\n";
    auto assembled=asm_lifter::assembleTemplate(text);
    if (!assembled)report_fatal_error(Twine("buffer MOV recipe: ")+toString(assembled.takeError()));
    auto &object=*assembled->getBinary();SmallVector<uint8_t> bytes;
    uint64_t instruction=0,fixup=0;
    for (auto section:object.sections())if (cantFail(section.getName())==".text") {
      auto data=cantFail(section.getContents());bytes.append(data.bytes_begin(),data.bytes_end());
    }
    for (auto symbol:object.symbols()) {
      StringRef label=cantFail(symbol.getName());
      if (label=="__instruction")instruction=cantFail(symbol.getAddress());
      if (label=="__fixup")fixup=cantFail(symbol.getAddress());
    }
    std::string semantic="buffer-mov-v1:"+name+";single-MOV;original-base/byte-extent;"
      "offset<=extent&&width<=extent-offset;LFENCE-before-address;no-pointer-output;"
      "original-flags-preserved;invalid-window=no-access;"+
      std::string(store?"store:no-fault-recovery,result=0-or-u64-minus1;":
        "load:EX_TYPE_UACCESS,value+u32-status;invalid=value0,status1;")+
      (seed?"fault-seed=selected-address;":"fault-seed=zero;");
    header+="#define EBPFOS_"+name+"_NATIVE { "+cBytes(bytes)+" }\n";
    header+="#define EBPFOS_"+name+"_SHA256 { "+cBytes(digest(semantic))+" }\n";
    if (!store)header+="#define EBPFOS_"+name+"_INSN "+std::to_string(instruction)+"\n"+
        "#define EBPFOS_"+name+"_FIXUP "+std::to_string(fixup)+"\n";
  }
  write(directory,"koperation_buffer_mov.generated.h",header);
}
} // namespace koperation_data
