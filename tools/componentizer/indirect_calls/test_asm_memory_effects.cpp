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
  for(StringRef text:{"cli","sti","stac","clac","pause","lfence","mfence","sfence"}) {
    auto value=effects(text);assert(value && !value->reads && !value->writes && !value->requiresNoRedZone);
  }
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
