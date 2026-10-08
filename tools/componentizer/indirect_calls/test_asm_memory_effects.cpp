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
  auto read=effects("movq (%rax), %rbx","~{rbx},~{memory}");
  assert(read && read->reads && !read->writes);
  auto write=effects("movq %rax, (%rbx)");
  assert(write && !write->reads && write->writes);
  auto macro=effects(".macro assignment\nmovq %rax, (%rbx)\n.endm\nassignment");
  assert(macro && macro->writes);
  for(StringRef text:{"callq target","jmp target","retq","syscall","ud2",
      ".byte 0x90",".fill 1, 1, 0x90",".p2align 4",
      ".section .altinstr_replacement,\"ax\"\nmovq %rax, (%rbx)",
      ".reloc ., R_X86_64_PC32, target","lock; nop","not_an_instruction"})
    assert(!effects(text));
  auto *pointer=ConstantPointerNull::get(PointerType::getUnqual(context));
  auto *operandSignature=FunctionType::get(builder.getVoidTy(),{pointer->getType()},false);
  auto *operandAssembly=InlineAsm::get(operandSignature,"","r,~{memory}",true);
  assert(!ebpfos::assemblyMemoryEffects(*builder.CreateCall(operandAssembly,{pointer})));
  auto *outputAssembly=InlineAsm::get(FunctionType::get(builder.getInt64Ty(),false),"","=r",true);
  assert(!ebpfos::assemblyMemoryEffects(*builder.CreateCall(outputAssembly)));
  auto *aligned=InlineAsm::get(signature,"","~{memory}",true,true);
  assert(!ebpfos::assemblyMemoryEffects(*builder.CreateCall(aligned)));
  auto *barrier=builder.CreateCall(InlineAsm::get(signature,"","~{memory}",true));
  module.setTargetTriple("bpf");assert(!ebpfos::assemblyMemoryEffects(*barrier));
  outs()<<"MC callback memory effects: barriers, loads, stores, macros and conservative refusals pass\n";
}
