// SPDX-License-Identifier: GPL-2.0-only
#include "asm_memory_effects.h"
#include "llvm/IR/IRBuilder.h"
#include <cassert>
using namespace llvm;
int main() {
  LLVMContext context;Module module("effects",context);
  module.setTargetTriple("x86_64-pc-linux-gnu");
  auto *signature=FunctionType::get(Type::getVoidTy(context),false);
  auto *function=Function::Create(signature,GlobalValue::ExternalLinkage,"control",module);
  auto *block=BasicBlock::Create(context,"entry",function);IRBuilder<> builder(block);
  auto effects=[&](StringRef text,StringRef constraints="~{memory}") {
    auto *assembly=InlineAsm::get(signature,text,constraints,true);
    return ebpfos::assemblyMemoryEffects(*builder.CreateCall(assembly));
  };
  for(StringRef text:{"","# compiler barrier\n","nop","nop; nop"}) {
    auto value=effects(text);assert(value && !value->reads && !value->writes);
  }
  // Local branches and cycles have no hidden memory effect. They still use
  // the complete emitted object, including padding and instruction boundaries.
  for(StringRef text:{"testl %eax,%eax; jz 2f; 1: decl %eax; jnz 1b; 2: nop",
      "jmp 1f; .p2align 4; 1: nop; jmp 2f; .p2align 4; 2: decl %eax; jnz 2b",
      ".balignw 4,0x9090; 1: decl %eax; jnz 1b",
      "1: pause; jmp 1b"}) {
    auto value=effects(text);
    assert(value && !value->reads && !value->writes && !value->requiresNoRedZone);
  }
  auto localRead=effects("testl %eax,%eax; jz 1f; movq (%rbx),%rax; 1: nop");
  assert(localRead && localRead->reads && !localRead->writes);
  for(StringRef text:{"testl %eax,%eax; jz 1f; movq %rax,(%rbx); 1: nop",
      "1: pushq %rax; popq %rax; jmp 1b", "1: callq target; jmp 1b",
      "1: movq %rax,%rsp; jmp 1b", "1: movl %eax,%esp; jmp 1b",
      ".p2align 4,0; 1: decl %eax; jnz 1b",
      ".balignw 4,0x90; 1: decl %eax; jnz 1b",
      "jmp 1f+1; 1: movabsq $$0,%rax", "jmp target", "jmp *%rax",
      ".byte 0x90; jmp 1f; 1: nop"})
    assert(!effects(text));
  for(StringRef text:{"cli","sti","stac","clac","pause","lfence","mfence","sfence"}) {
    auto value=effects(text);assert(value && !value->reads && !value->writes && !value->requiresNoRedZone);
  }
  // Architectural register queries do not access source callback storage.
  // Their implicit output registers still invalidate later address uses.
  for(StringRef text:{"cpuid","rdtsc","rdtscp","rdpmc","rdpkru","wrpkru"}) {
    auto value=effects(text);
    assert(value && !value->reads && !value->writes && !value->pointerRead &&
      !value->unknownReads && !value->unknownWrites && !value->requiresNoRedZone);
  }
  for(StringRef text:{"movq %cr0, %rax","movq %cr2, %rbx","movq %cr3, %rcx",
      "movq %cr4, %rdx","movq %cr8, %r8"}) {
    auto value=effects(text);
    assert(value && !value->reads && !value->writes && value->accesses.empty() &&
      !value->unknownReads && !value->unknownWrites && !value->pointerRead);
  }
  for(StringRef text:{"lidt (%rax)","lgdt 8(%rbx)"}) {
    auto value=effects(text);
    assert(value && value->reads && !value->writes && value->unknownReads &&
      !value->unknownWrites && !value->pointerRead && value->accesses.size()==1 &&
      value->accesses[0].bytes==10 && value->accesses[0].reads && !value->accesses[0].writes);
  }
  for(StringRef text:{"sidt (%rax)","sgdt (%rax)"}) {
    auto value=effects(text);
    assert(!value || value->writes || value->unknownWrites);
  }
  // Translation-state operands do not dereference or assign callback
  // storage. Opaque reads retain CPU observers; adjacent stores are still
  // actual writes, including through a register changed earlier in the stream.
  for(StringRef text:{"movq %rax, %cr0","movq %rbx, %cr2","movq %rcx, %cr3",
      "movq %rdx, %cr4","movq %r8, %cr8","invlpg (%rax)",
      "invlpg 8(%rbx,%rcx,4)"}) {
    auto value=effects(text);
    assert(value && !value->writes && !value->unknownWrites && value->unknownReads &&
      value->accesses.empty() && !value->pointerRead);
  }
  for(StringRef text:{"movq %rax, %cr4; movq %rcx, (%rbx)",
      "invlpg (%rax); movq %rcx, (%rbx)"}) {
    auto value=effects(text);
    assert(value && value->writes && !value->unknownWrites && value->unknownReads &&
      value->accesses.size()==1 && value->accesses[0].bank==3);
  }
  auto invalidatedAddress=effects("movq %cr3, %rax; invlpg (%rax); movq %rbx, (%rax)");
  assert(invalidatedAddress && invalidatedAddress->writes && invalidatedAddress->unknownWrites &&
    invalidatedAddress->unknownReads && invalidatedAddress->accesses.empty());
  for(StringRef text:{"lock; invlpg (%rax)","invlpg (%rax); callq target",
      "movq %rax, %cr4; rdmsr"})assert(!effects(text));
  auto invalidationDescriptor=effects("invpcid 8(%rbx), %rax");
  assert(invalidationDescriptor && invalidationDescriptor->reads && !invalidationDescriptor->writes &&
    invalidationDescriptor->unknownReads && !invalidationDescriptor->unknownWrites &&
    invalidationDescriptor->accesses.size()==1 && invalidationDescriptor->accesses[0].bytes==16 &&
    invalidationDescriptor->accesses[0].offset==8 && !invalidationDescriptor->pointerRead);
  auto changedDescriptor=effects("movq %rcx, %rbx; invpcid (%rbx), %rax");
  assert(changedDescriptor && changedDescriptor->reads && changedDescriptor->unknownReads &&
    !changedDescriptor->writes && changedDescriptor->accesses.empty());
  auto descriptorWriter=effects("invpcid (%rax), %rcx; movq %rdx, (%rbx)");
  assert(descriptorWriter && descriptorWriter->reads && descriptorWriter->writes &&
    !descriptorWriter->unknownWrites && descriptorWriter->accesses.size()==2 &&
    descriptorWriter->accesses[0].bytes==16 && descriptorWriter->accesses[1].bytes==8);
  assert(!effects("lock; invpcid (%rax), %rcx"));
  for(StringRef text:{"sidt (%rax)","sgdt 8(%rbx)"}) {
    auto value=effects(text);
    assert(value && !value->reads && value->writes && !value->unknownReads &&
      !value->unknownWrites && !value->pointerRead && value->accesses.size()==1 &&
      value->accesses[0].bytes==10 && !value->accesses[0].reads && value->accesses[0].writes);
  }
  // A changed destination, indexed address or literal body keeps its
  // unknown write; ordinary neighboring writes retain their own spans.
  for(StringRef text:{"movq %rcx, %rax; sidt (%rax)","sgdt (%rax,%rcx,8)"}) {
    auto value=effects(text);
    assert(value && value->writes && value->unknownWrites && value->accesses.empty());
  }
  auto descriptorStoreAndWrite=effects("sidt (%rax); movq %rcx, (%rbx)");
  assert(descriptorStoreAndWrite && descriptorStoreAndWrite->writes &&
    !descriptorStoreAndWrite->unknownWrites && descriptorStoreAndWrite->accesses.size()==2 &&
    descriptorStoreAndWrite->accesses[0].bytes==10 && descriptorStoreAndWrite->accesses[1].bytes==8);
  assert(!effects(".byte 0x0f,0x01,0x08")); // SIDT is never an addressless state operation.
  assert(!effects("lock; sgdt (%rax)"));
  auto controlAddress=effects("movq %cr4, %rax; movq %rbx, (%rax)");
  assert(controlAddress && controlAddress->writes && controlAddress->unknownWrites &&
    controlAddress->accesses.empty());
  auto descriptorAndWrite=effects("lidt (%rax); movq %rax, (%rbx)");
  assert(descriptorAndWrite && descriptorAndWrite->reads && descriptorAndWrite->writes &&
    !descriptorAndWrite->unknownWrites && descriptorAndWrite->accesses.size()==2);
  auto descriptorAddress=effects("movq %cr3, %rax; lidt (%rax)");
  assert(descriptorAddress && descriptorAddress->reads && descriptorAddress->unknownReads &&
    !descriptorAddress->writes && descriptorAddress->accesses.empty());
  auto literalControlRead=effects(".byte 0x0f,0x20,0xe0");
  assert(literalControlRead && !literalControlRead->reads && !literalControlRead->writes);
  for(StringRef text:{".byte 0x0f,0x22,0xe0",".byte 0x0f,0x20,0xe0; movq %rax,(%rbx)"})
    assert(!effects(text));
  for(StringRef text:{"inb %dx, %al","inw %dx, %ax","inl %dx, %eax",
      "inb $$4, %al","inw $$4, %ax","inl $$4, %eax",
      "outb %al, %dx","outw %ax, %dx","outl %eax, %dx",
      "outb %al, $$4","outw %ax, $$4","outl %eax, $$4"}) {
    auto value=effects(text);
    assert(value && !value->reads && !value->writes && !value->pointerRead &&
      !value->unknownReads && !value->unknownWrites && !value->requiresNoRedZone);
  }
  // An input changes the accumulator used by a later address; an output
  // leaves ordinary data addresses intact. Neither erases adjacent accesses.
  for(StringRef text:{"inb %dx, %al; movq %rbx, (%rax)",
      "inw %dx, %ax; movq %rbx, (%rax)","inl %dx, %eax; movq (%rax), %rbx"}) {
    auto value=effects(text);
    assert(value && (value->unknownReads || value->unknownWrites) && value->accesses.empty());
  }
  auto portAndWrite=effects("outl %eax, %dx; movq %rax, (%rbx)");
  assert(portAndWrite && portAndWrite->writes && !portAndWrite->unknownWrites &&
    portAndWrite->accesses.size()==1 && portAndWrite->accesses[0].bank==3);
  for(StringRef text:{"insb","insw","insl","outsb","outsw","outsl",
      "rep insb","rep outsl"}) {
    auto value=effects(text);
    assert(!value || value->unknownReads || value->unknownWrites);
  }
  auto *portCall=builder.CreateCall(InlineAsm::get(signature,"inl %dx, %eax","~{memory}",true));
  auto portMemory=portCall->getMemoryEffects();auto portAttributes=portCall->getAttributes();
  assert(ebpfos::assemblyMemoryEffects(*portCall) && portCall->getMemoryEffects()==portMemory &&
    portCall->getAttributes()==portAttributes && cast<InlineAsm>(portCall->getCalledOperand())->hasSideEffects());
  auto msrRecord=[](StringRef instruction,unsigned data,StringRef origin="1b",StringRef resume="2b") {
    return (Twine("1: ")+instruction+"; xorl %ebx,%ebx\n2:\n"
      ".pushsection __ex_table,\"aM\",@progbits,12\n.balign 4\n.long ("+origin+") - .\n.long ("+
      resume+") - .\n.long "+Twine(data)+"\n.popsection\n").str();
  };
  // Include the actual fault continuation, not just the register opcode.
  // Safe handlers change saved outputs only; unchecked/MCE handlers may log.
  for(unsigned reg=0;reg<16;++reg)if(reg!=4)for(auto type:{10U,11U}) {
    auto value=effects(msrRecord(type==10 ? "wrmsr" : "rdmsr",type|(reg<<8)));
    assert(value && !value->reads && !value->writes && !value->unknownReads && !value->unknownWrites);
  }
  for(unsigned type:{8U,9U,12U,13U,1U,7U,20U,0U,255U})
    assert(!effects(msrRecord(type==8 || type==12 ? "wrmsr" : "rdmsr",type)));
  for(unsigned data:{10U|(4U<<8),11U|(4U<<8),11U|(1U<<12),10U|(1U<<16)})
    assert(!effects(msrRecord((data&255)==10 ? "wrmsr" : "rdmsr",data)));
  for(auto text:{msrRecord("rdmsr",10),msrRecord("wrmsr",11),msrRecord("nop",11),
      msrRecord("rdmsr",11,"1b+1"),msrRecord("rdmsr",11,"2b"),
      msrRecord("rdmsr",11,"1b","1b+1"),msrRecord("rdmsr",11,"1b","unavailable"),
      msrRecord("rdmsr; movq %rax,(%rbx)",11),msrRecord("rdmsr; callq target",11),
      msrRecord("rdmsr; rdmsr",11),msrRecord("rdmsr",11)+".pushsection __ex_table,\"aM\",@progbits,12\n.byte 0\n.popsection\n"})
    assert(!effects(text));
  assert(!effects("rdmsr") && !effects("wrmsr"));
  // Reads remain effects even when both MSR success and fault are data-only.
  auto safeRead=effects(msrRecord("rdmsr; movq (%rax),%rbx",11));
  assert(safeRead && safeRead->reads && safeRead->unknownReads && !safeRead->writes);
  auto *safeMsrCall=builder.CreateCall(InlineAsm::get(signature,msrRecord("rdmsr",11),"~{memory}",true));
  auto safeMemory=safeMsrCall->getMemoryEffects();auto safeAttributes=safeMsrCall->getAttributes();
  assert(ebpfos::assemblyMemoryEffects(*safeMsrCall) && safeMsrCall->getMemoryEffects()==safeMemory &&
    safeMsrCall->getAttributes()==safeAttributes && cast<InlineAsm>(safeMsrCall->getCalledOperand())->hasSideEffects());
  for(StringRef text:{"cpuid; movq %rax, (%rbx)","rdtscp; movq %rax, (%rcx)",
      "rdpmc; movq %rdx, (%rax)"}) {
    auto value=effects(text);
    assert(value && value->writes && value->unknownWrites && value->accesses.empty());
  }
  auto pkruWrite=effects("rdpkru; movq %rbx, (%rax)");
  assert(pkruWrite && pkruWrite->writes && pkruWrite->unknownWrites && pkruWrite->accesses.empty());
  auto pkruRead=effects("rdpkru; movq (%rdx), %rbx");
  assert(pkruRead && pkruRead->reads && pkruRead->unknownReads && pkruRead->accesses.empty());
  auto unchangedAddress=effects("wrpkru; movq %rax, (%rbx)");
  assert(unchangedAddress && unchangedAddress->writes && !unchangedAddress->unknownWrites &&
    unchangedAddress->accesses.size()==1 && unchangedAddress->accesses[0].bank==3);
  // Older assemblers used emitted opcode bytes for these register operations.
  // Decode the complete object; instruction and byte buffers lose ordering.
  for(StringRef text:{".byte 0x0f,0x01,0xee", ".byte 0x0f; .byte 0x01,0xef",
      ".byte 0x0f; rdpkru"}) {
    auto value=effects(text);
    if(text==".byte 0x0f; rdpkru") {assert(!value);continue;}
    assert(value && !value->reads && !value->writes && !value->unknownReads && !value->unknownWrites);
  }
  for(StringRef text:{".byte 0x0f,0x01", ".byte 0x90", ".byte 0xf4",
      ".byte 0x0f,0x01,0xee; movq %rax,(%rbx)",
      ".byte 0x0f,0x01,0xee; callq target", ".byte 0x0f,0x01,0xee; nop",
      ".byte 0x0f,0x01,0xee; retq", ".byte 0x0f,0x01,0xee; jmp *%rax",
      ".byte 0x48,0x0f,0xc7,0xf0", ".byte 0x0f,0x01,0xee; .long 0"})assert(!effects(text));
  auto *pkruCall=builder.CreateCall(InlineAsm::get(signature,".byte 0x0f,0x01,0xee","~{memory}",true));
  auto originalMemory=pkruCall->getMemoryEffects();auto originalAttributes=pkruCall->getAttributes();
  assert(ebpfos::assemblyMemoryEffects(*pkruCall));
  assert(pkruCall->getMemoryEffects()==originalMemory && pkruCall->getAttributes()==originalAttributes &&
    cast<InlineAsm>(pkruCall->getCalledOperand())->hasSideEffects());
  auto queryRead=effects("rdtsc; movq (%rax), %rbx");
  assert(queryRead && queryRead->reads && queryRead->unknownReads && queryRead->accesses.empty());
  auto independentWrite=effects("cpuid; movq %rax, (%r8)");
  assert(independentWrite && independentWrite->writes && !independentWrite->unknownWrites &&
    independentWrite->accesses.size()==1 && independentWrite->accesses[0].bank==8);
  for(StringRef text:{"cpuid; callq target","rdtsc; jmpq *%rax","rdpmc; .byte 0x90"})
    assert(!effects(text));
  auto flags=effects("pushfq; popq %rax");
  assert(flags && flags->reads && flags->writes && flags->requiresNoRedZone &&
    !flags->unknownReads && !flags->unknownWrites && flags->accesses.empty());
  auto flagsTwice=effects("pushfq; popq %rax; pushfq; popq %rbx");
  assert(flagsTwice && flagsTwice->requiresNoRedZone && !flagsTwice->unknownWrites);
  for(StringRef text:{"pushfq","pushfq; popq %rsp",
      "pushfq; nop; popq %rax","pushfq; pushfq; popq %rax; popq %rbx",
      "addq $$8, %rsp; pushfq; popq %rax","movq %rax, %rsp; pushfq; popq %rbx",
      "pushfq; popq (%rax)","pushfq; popq %rax; callq target"})
    assert(!effects(text));
  for(StringRef text:{"pushfw; popw %ax","pushq %rax; popfq","popq %rax"}) {
    auto value=effects(text);assert(!value || value->unknownReads || value->unknownWrites);
  }
  auto flagsAndWrite=effects("cli; movq %rax, (%rbx); sti");
  assert(flagsAndWrite && flagsAndWrite->writes && !flagsAndWrite->requiresNoRedZone);
  auto read=effects("movq (%rax), %rbx","~{rbx},~{memory}");
  assert(read && read->reads && !read->writes && read->pointerRead && read->pointerRead->resultBank==3);
  auto changedRead=effects("movq (%rax), %rbx; addq $$8, %rbx","~{rbx},~{memory},~{cc}");
  assert(changedRead && !changedRead->pointerRead);
  auto narrowRead=effects("movl (%rax), %ebx","~{rbx},~{memory}");
  assert(narrowRead && !narrowRead->pointerRead);
  auto write=effects("movq %rax, (%rbx)");
  assert(write && !write->reads && write->writes);
  auto macro=effects(".macro assignment\nmovq %rax, (%rbx)\n.endm\nassignment");
  assert(macro && macro->writes);
  for(StringRef text:{"callq target","jmp target","retq","syscall",
      ".byte 0x90",".fill 1, 1, 0x90",".p2align 4",
      ".section .altinstr_replacement,\"ax\"\nmovq %rax, (%rbx)",
      ".reloc ., R_X86_64_PC32, target","lock; nop","not_an_instruction"})
    assert(!effects(text));
  auto trap=effects("ud2");
  assert(trap && !trap->reads && !trap->writes && !trap->requiresNoRedZone);
  auto alternative=[](StringRef original,StringRef replacement,unsigned flags=0) {
    return (Twine("771: ")+original+"\n772:\n.pushsection .altinstructions,\"aM\",@progbits,14\n"
      ".long 771b - .\n.long 774f - .\n.long "+Twine(flags)+"\n.byte 772b-771b\n.byte 775f-774f\n.popsection\n"
      ".pushsection .altinstr_replacement,\"ax\"\n774: "+replacement+"\n775:\n.popsection\n").str();
  };
  for(StringRef replacement:{"clac","stac","pause","lfence","ud2"}) {
    auto value=effects(alternative("nop; nop; nop",replacement));
    assert(value && !value->reads && !value->writes);
  }
  for(StringRef replacement:{"cpuid","rdtsc","rdtscp","rdpmc"}) {
    auto value=effects(alternative("nop; nop; nop",replacement));
    assert(value && !value->reads && !value->writes && !value->pointerRead);
  }
  assert(!effects(alternative("cpuid; nop","movq %rax, (%rbx)")));
  auto padded=effects(alternative(".skip 3,0x90","stac",1U<<16));
  assert(padded && !padded->reads && !padded->writes);
  auto alternativeRead=effects(alternative("nop; nop; nop","movq (%rbx), %rax"));
  assert(alternativeRead && alternativeRead->reads && alternativeRead->unknownReads && !alternativeRead->writes);
  for(StringRef replacement:{"movq %rax, (%rbx)","callq target","jmpq *%rax",
      ".byte 0x90",".fill 1,1,0","syscall"})assert(!effects(alternative("nop; nop; nop; nop; nop; nop; nop",replacement)));
  assert(!effects(alternative("movq %rax, (%rbx)","nop")));
  assert(!effects(alternative(".byte 0x90","stac")));
  assert(!effects(alternative("nop","lfence"))); // replacement exceeds original span.
  assert(!effects(alternative("nop; nop; nop","stac",2U<<16))); // direct-call patch flag.
  assert(!effects(alternative("nop; nop; nop","stac")+".pushsection .extra,\"a\"\n.long 0\n.popsection"));
  auto annotated=effects(alternative("nop; nop; nop","912: .pushsection .discard.annotate_data,\"M\",@progbits,8\n"
      ".long 912b - .\n.long 1\n.popsection\nstac"));
  assert(annotated && !annotated->reads && !annotated->writes);
  auto branchEffects=[&](StringRef text) {
    auto *entry=BasicBlock::Create(context,"branch",function);
    auto *fallthrough=BasicBlock::Create(context,"fallthrough",function);
    auto *taken=BasicBlock::Create(context,"taken",function);
    IRBuilder<> branch(entry);auto *assembly=InlineAsm::get(signature,text,"!i,~{memory}",true);
    auto *call=branch.CreateCallBr(signature,assembly,fallthrough,{taken});
    return ebpfos::assemblyMemoryEffects(*call);
  };
  auto exit=branchEffects("jmp ${0:l}");assert(exit && !exit->reads && !exit->writes);
  auto alternateExit=branchEffects(alternative("jmp 6f; .skip 3,0x90","jmp ${0:l}")+"6:\n");
  assert(alternateExit && !alternateExit->reads && !alternateExit->writes);
  auto fallthroughExit=branchEffects(alternative("jmp 6f","nop")+"6: jmp ${0:l}\n");
  assert(fallthroughExit && !fallthroughExit->reads && !fallthroughExit->writes);
  auto auxiliaryExit=branchEffects(alternative("jmp 6f; .skip 3,0x90","nop")+
    ".pushsection .altinstr_aux,\"ax\"\n6: testb $$1, external_data\njnz ${0:l}\njmp ${0:l}\n.popsection");
  assert(auxiliaryExit && auxiliaryExit->reads && auxiliaryExit->unknownReads && !auxiliaryExit->writes);
  assert(!branchEffects(alternative("jmp 6f; .skip 3,0x90","nop")+
    ".pushsection .altinstr_aux,\"ax\"\n6: movb $$1, external_data\njmp ${0:l}\n.popsection"));
  for(StringRef text:{"jmp target","jmp __inline_mc_exit_2","jmp __inline_mc_exit_1+1",
      "jmp *%rax","movq %rax,(%rbx); jmp ${0:l}","callq target; jmp ${0:l}",".byte 0x90; jmp ${0:l}"})
    assert(!branchEffects(text));
  assert(!branchEffects(alternative("jmp 771b+1; .skip 3,0x90","jmp ${0:l}")));
  auto stackFence=effects("lock; addl $$0, -4(%rsp)");
  assert(stackFence && stackFence->reads && stackFence->writes && stackFence->requiresNoRedZone &&
    !stackFence->unknownReads && !stackFence->unknownWrites && stackFence->accesses.empty());
  for(StringRef text:{"movq %rax, -8(%rsp)","movl %eax, -4(%rsp)","movb %al, -1(%rsp)"}) {
    auto value=effects(text);assert(value && value->requiresNoRedZone && !value->unknownWrites);
  }
  for(StringRef text:{"movq %rax, -16(%rsp)","movq %rax, -4(%rsp)","movq %rax, 0(%rsp)","movq %rax, 8(%rsp)",
      "movq %rax, %gs:-8(%rsp)","addq $$8, %rsp; movq %rax, -8(%rsp)",
      "movq %rax, %rsp; movq %rbx, -8(%rsp)","movq %rax, -8(%rsp,%rbx,8)"}) {
    auto value=effects(text);assert(!value || value->unknownWrites);
  }
  auto *pointer=ConstantPointerNull::get(PointerType::getUnqual(context));
  auto *operandSignature=FunctionType::get(builder.getVoidTy(),{pointer->getType()},false);
  auto *operandAssembly=InlineAsm::get(operandSignature,"","r,~{memory}",true);
  auto operand=ebpfos::assemblyMemoryEffects(*builder.CreateCall(operandAssembly,{pointer}));
  assert(operand && !operand->reads && !operand->writes);
  auto *outputAssembly=InlineAsm::get(FunctionType::get(builder.getInt64Ty(),false),"","=r",true);
  auto output=ebpfos::assemblyMemoryEffects(*builder.CreateCall(outputAssembly));
  assert(output && !output->reads && !output->writes);
  auto inputEffects=[&](StringRef text,StringRef constraints) {
    return ebpfos::assemblyMemoryEffects(*builder.CreateCall(
      InlineAsm::get(operandSignature,text,constraints,true),{pointer}));
  };
  auto operandRead=inputEffects("movq ($0), %rax","r,~{rax},~{memory}");
  assert(operandRead && operandRead->reads && !operandRead->writes);
  auto operandWrite=inputEffects("movq %rax, ($0)","r,~{memory}");
  assert(operandWrite && !operandWrite->reads && operandWrite->writes);
  auto *tiedSignature=FunctionType::get(builder.getInt64Ty(),{builder.getInt64Ty()},false);
  auto tied=ebpfos::assemblyMemoryEffects(*builder.CreateCall(
    InlineAsm::get(tiedSignature,"addq $$1, $0","=r,0,~{memory},~{cc}",true),{builder.getInt64(7)}));
  assert(tied && !tied->reads && !tied->writes);
  auto *flagSignature=FunctionType::get(builder.getInt1Ty(),{builder.getInt64Ty()},false);
  auto flag=ebpfos::assemblyMemoryEffects(*builder.CreateCall(
    InlineAsm::get(flagSignature,"testq $1, $1","={@ccz},r,~{memory}",true),{builder.getInt64(7)}));
  assert(flag && !flag->reads && !flag->writes);
  // The same template can encode different instructions for two constants.
  auto *immediateSignature=FunctionType::get(builder.getVoidTy(),{builder.getInt64Ty()},false);
  auto *immediateAssembly=InlineAsm::get(immediateSignature,
    ".if ${0:c}\nmovq %rax, (%rbx)\n.else\nnop\n.endif","i,~{memory}",true);
  auto zero=ebpfos::assemblyMemoryEffects(*builder.CreateCall(immediateAssembly,{builder.getInt64(0)}));
  auto one=ebpfos::assemblyMemoryEffects(*builder.CreateCall(immediateAssembly,{builder.getInt64(1)}));
  assert(zero && !zero->reads && !zero->writes && one && one->writes);
  auto memoryRead=inputEffects("movq $0, %rax","*m,~{rax},~{memory}");
  assert(memoryRead && memoryRead->reads && !memoryRead->unknownReads &&
         memoryRead->accesses.size()==1 && memoryRead->accesses[0].bytes==8);
  auto memoryWrite=inputEffects("movq %rax, $0","=*m,~{memory}");
  assert(memoryWrite && memoryWrite->writes && !memoryWrite->unknownWrites &&
         memoryWrite->accesses.size()==1 && memoryWrite->accesses[0].bank==8);
  auto perCpu=inputEffects("incl %gs:$0","=*m,~{memory},~{cc}");
  assert(perCpu && perCpu->reads && perCpu->writes && !perCpu->unknownWrites &&
         perCpu->accesses.size()==1 && perCpu->accesses[0].bytes==4 && perCpu->accesses[0].perCpu);
  auto changed=inputEffects("xorq $0, $0; movq ($0), %rax","r,~{rax},~{memory},~{cc}");
  assert(changed && changed->reads && changed->unknownReads && changed->accesses.empty());
  auto bitString=inputEffects("btq %rax, ($0)","r,~{memory},~{cc}");
  assert(bitString && bitString->reads && !bitString->unknownReads && bitString->accesses.size()==1 &&
    bitString->accesses[0].bitIndexBank==0 && bitString->accesses[0].bytes==8);
  for(StringRef text:{"btsq $$200, $0","btrq $$63, $0","btcq $$255, $0"}) {
    auto value=inputEffects(text,"=*m,~{memory},~{cc}");
    assert(value && value->reads && value->writes && !value->unknownWrites &&
      value->accesses.size()==1 && value->accesses[0].bytes==8 && !value->accesses[0].bitIndexBank);
  }
  auto bits32=inputEffects("btrl %eax, 16$0","=*m,~{memory},~{cc}");
  auto bits16=inputEffects("btw %ax, $0","*m,~{memory},~{cc}");
  assert(bits32 && bits32->accesses.size()==1 && bits32->accesses[0].bytes==4 &&
    bits32->accesses[0].offset==16 && bits32->accesses[0].bitIndexBank==0);
  assert(bits16 && bits16->accesses.size()==1 && bits16->accesses[0].bytes==2 &&
    bits16->accesses[0].bitIndexBank==0 && !bits16->writes);
  auto bitsChanged=inputEffects("xorl %eax, %eax; btsq %rax, $0","=*m,~{memory},~{cc}");
  assert(bitsChanged && bitsChanged->unknownWrites && bitsChanged->accesses.empty());
  auto bitsIndexed=inputEffects("btsq %rax, (%rbx,$0,8)","r,~{memory},~{cc}");
  assert(bitsIndexed && bitsIndexed->unknownWrites && bitsIndexed->accesses.empty());
  auto displaced=inputEffects("movw %ax, 37($0)","r,~{memory}");
  assert(displaced && displaced->writes && displaced->accesses.size()==1 &&
         displaced->accesses[0].offset==37 && displaced->accesses[0].bytes==2);
  const std::string lockRecord=".pushsection .smp_locks,\"a\"\n.balign 4\n.long 671f - .\n.popsection\n671: lock; ";
  auto locked=inputEffects(lockRecord+"incq $0","=*m,~{memory},~{cc}");
  assert(locked && locked->reads && locked->writes && !locked->unknownReads && !locked->unknownWrites &&
         locked->accesses.size()==1 && locked->accesses[0].bytes==8);
  auto twice=inputEffects(lockRecord+"incq $0\n"+lockRecord+"decq $0","=*m,~{memory},~{cc}");
  assert(twice && twice->accesses.size()==2 && !twice->unknownWrites);
  auto lockedBits=inputEffects(lockRecord+"btsq %rax, $0","=*m,~{memory},~{cc}");
  assert(lockedBits && lockedBits->accesses.size()==1 && !lockedBits->unknownWrites &&
    lockedBits->accesses[0].bitIndexBank==0);
  assert(!inputEffects(lockRecord+"btq %rax, $0","*m,~{memory},~{cc}"));
  auto lockedChanged=inputEffects("xorq $0, $0\n"+lockRecord+"incq ($0)","r,~{memory},~{cc}");
  assert(lockedChanged && lockedChanged->unknownWrites && lockedChanged->accesses.empty());
  for(StringRef invalid:{
      ".pushsection .smp_locks,\"a\"\n.long 671f - .\n.popsection\n671: nop",
      ".pushsection .smp_locks,\"a\"\n.short 671f - .\n.popsection\n671: lock; incq $0",
      ".pushsection .smp_locks,\"a\"\n.long external - .\n.popsection\nlock; incq $0",
      ".pushsection .smp_locks,\"a\"\n.long 671f - . + 1\n.popsection\n671: lock; incq $0",
      ".pushsection .smp_locks,\"aw\"\n.long 671f - .\n.popsection\n671: lock; incq $0",
      ".pushsection .smp_locks,\"ax\"\n.long 671f - .\n.popsection\n671: lock; incq $0",
      ".pushsection .smp_locks,\"a\"\n.long 671f - .\n.popsection\n671: lock; nop",
      ".pushsection .smp_locks,\"a\"\n.long 671f - . + 1\n.popsection\n671: movb $$240, %al",
      ".pushsection .smp_locks,\"a\"\n.long 671f - .\n.popsection\n671: lock",
      ".pushsection .smp_locks,\"a\"\n.long 671f - .\n.popsection\n671: .byte 0xf0\nincq $0",
      ".pushsection .smp_locks,\"a\"\n.long 671f - .\n.popsection\n671: lock; incq $0\ncallq external",
      ".pushsection .smp_locks,\"a\"\n.long 671f - .\n.popsection\n671: lock; incq $0\n.pushsection .other,\"a\"\n.long 0\n.popsection"})
    assert(!inputEffects(invalid,"=*m,~{memory},~{cc}"));
  auto indexed=inputEffects("movq (%rax,$0,8), %rbx","r,~{rbx},~{memory}");
  assert(indexed && indexed->reads && indexed->unknownReads && indexed->accesses.empty());
  assert(!inputEffects("movq $0, %rax","rm,~{rax},~{memory}"));
  assert(!inputEffects("callq *$0","r,~{memory}"));
  assert(!inputEffects("jmp *$0","r,~{memory}"));
  assert(!inputEffects(".byte 0x90\nmovq ($0), %rax","r,~{memory}"));
  auto *symbolAssembly=InlineAsm::get(operandSignature,"movq $0, %rax","i,~{rax}",true);
  assert(!ebpfos::assemblyMemoryEffects(*builder.CreateCall(symbolAssembly,{function})));
  auto *aligned=InlineAsm::get(signature,"","~{memory}",true,true);
  assert(!ebpfos::assemblyMemoryEffects(*builder.CreateCall(aligned)));
  auto *barrier=builder.CreateCall(InlineAsm::get(signature,"","~{memory}",true));
  module.setTargetTriple("bpf");assert(!ebpfos::assemblyMemoryEffects(*barrier));
  outs()<<"MC callback memory effects: scalar and bit-string footprints, per-CPU operands, changed/indexed refusals and existing controls pass\n";
}
