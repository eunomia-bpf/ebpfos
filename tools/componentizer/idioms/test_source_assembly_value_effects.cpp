// SPDX-License-Identifier: GPL-2.0-only
#include "source_memory_effects.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
  bool previous=argc==2 && llvm::StringRef(argv[1])=="--before";
  LLVMContext context;Module module("source-effects",context);
  module.setTargetTriple("x86_64-pc-linux-gnu");
  auto *signature=FunctionType::get(Type::getVoidTy(context),false);
  auto *function=Function::Create(signature,GlobalValue::ExternalLinkage,"test",module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
  unsigned count=0;
  auto check=[&](StringRef text,bool preserves,StringRef constraints="~{memory}") {
    auto *assembly=InlineAsm::get(signature,text,constraints,true);
    auto *call=builder.CreateCall(assembly);
    auto original=call->getAttributes();
    // Contradictory optimizer memory attributes cannot change machine effects.
    call->setMemoryEffects(MemoryEffects::none());
    bool actual=ebpfos::sourceAssemblyPreservesValues(*call);
    if(actual!=preserves)errs()<<"effect mismatch: "<<text<<" expected="<<preserves<<" actual="<<actual<<'\n';
    assert(actual==preserves);
    assert(ebpfos::sourceCallNeedsWriterProof(*call)==!preserves);
    call->setAttributes(original);++count;
    return call;
  };
  for(StringRef text:{"", "  ", "# barrier\n", "nop", "nop; nop",
      "movq %rax,%rbx", "movl (%rax),%ebx", "movq %gs:(%rax),%rbx",
      "addq %rax,%rbx", "xorl %eax,%eax", "bsfq %rax,%rbx"})check(text,true);
  for(StringRef text:{"movq %rax,(%rbx)", "movb $$1,%gs:(%rax)",
      "xchgq %rax,(%rbx)", "lock; orl $$1,(%rax)", "rep stosb", "pushq %rax",
      "pushfq; popq %rax", "callq writer", "callq *%rax", "retq", "syscall",
      "ud2", "jmp 1f; 1: nop", "1: decl %eax; jnz 1b", "wrmsr",
      "outl %eax,%dx", "sidt (%rax)", "xsave (%rax)", "fxsave (%rax)",
      "invlpg (%rax)", "movq %rax,%rsp", "movl %eax,%esp", "xchgq %rax,%rsp",
      "std", ".byte 0x90", ".byte 0x48,0x89,0x03", ".zero 8",
      ".p2align 4; nop", ".pushsection .other,\"ax\"; nop; .popsection",
      ".long unknown", ".reloc 0,R_X86_64_NONE,unknown\n nop", "invalid_opcode"})check(text,false);
  for(StringRef text:{"movq source_symbol(%rip),%rax", "movq %gs:source_symbol(%rip),%rax",
      "movq %gs:source_symbol,%rax", "movq source_symbol,%rax",
      "movabsq $$source_symbol,%rax", "leaq source_symbol(%rip),%rax",
      "testq %rax,source_symbol(%rip)", "addq source_symbol(%rip),%rax",
      "cmpq source_symbol(%rip),%rax"})check(text,!previous);
  for(StringRef text:{"movq %rax,source_symbol(%rip)", "incq source_symbol(%rip)",
      "xchgq %rax,source_symbol(%rip)", "callq source_symbol", "jmp source_symbol",
      "leaq source_symbol(%rip),%rsp", "movabsq $$source_symbol,%rsp",
      "movw $$source_symbol,%ax", "movb $$source_symbol,%al",
      "cmpl $$0,source_symbol(%rip)", "movq $$0,source_symbol(%rip)",
      ".reloc 0,R_X86_64_NONE,source_symbol\n nop"})check(text,false);
  // Native stack fences preserve value bits, with the atomic operation and
  // every other effect retained. Unlocked identities are not a concurrency
  // proof; unknown addresses are not a normal-RAM or stack proof.
  bool beforeStack=argc==2 && StringRef(argv[1])=="--before-stack-identities";
  for(StringRef width:{"b","w","l","q"}) {
    std::string displacement=width=="b"?"-1":width=="w"?"-2":width=="l"?"-4":"-8";
    for(StringRef operation:{"add","sub","or","xor","and"}) {
      std::string immediate=operation=="and"?"-1":"0";
      std::string text=(operation+width+" $$"+immediate+","+displacement+"(%rsp)").str();
      check("lock; "+text,!beforeStack);
      check(text,false);
      check("lock; "+(operation+width+" $$1,"+displacement+"(%rsp)").str(),false);
    }
  }
  for(StringRef text:{"lock addl $$0,-4(%rsp)",
      "movq (%rax),%rbx; lock; addl $$0,-4(%rsp)",
      "lock; andq $$-1,-128(%rsp)"})check(text,!beforeStack);
  for(StringRef text:{"lock; addl $$0,(%rax)","lock; addl $$0,-4(%rax)",
      "lock; addl $$0,%gs:-4(%rsp)","lock; addl $$0,-4(%rsp,%rax)",
      "lock; addl $$0,-129(%rsp)","lock; addl $$0,-1(%rsp)",
      "lock; addl $$unknown,-4(%rsp)","lock; addl $$0,source_symbol(%rip)",
      "subq $$8,%rsp; lock; addl $$0,-4(%rsp)",
      "lock; addl $$0,-4(%rsp); movq %rax,%rsp", "lock; nop; addl $$0,-4(%rsp)",
      "lock; adcl $$0,-4(%rsp)","lock; sbbl $$0,-4(%rsp)",
      "xacquire; lock; addl $$0,-4(%rsp)","xrelease; lock; orq $$0,-8(%rsp)",
      "rep; lock; addl $$0,-4(%rsp)","lock; lock; addl $$0,-4(%rsp)",
      ".byte 0xf0,0x83,0x44,0x24,0xfc,0"})check(text,false);
  // Actual indirect constraints, never a register alternative chosen by hand.
  auto *memorySignature=FunctionType::get(builder.getVoidTy(),{builder.getPtrTy()},false);
  auto *memory=InlineAsm::get(memorySignature,"cmpq $$0,$0","*m,~{flags}",true);
  auto *read=builder.CreateCall(memory,{ConstantPointerNull::get(builder.getPtrTy())});
  read->addParamAttr(0,Attribute::get(context,Attribute::ElementType,builder.getInt64Ty()));
  assert(ebpfos::sourceAssemblyPreservesValues(*read));++count;
  auto *write=InlineAsm::get(memorySignature,"movq $$0,$0","=*m",true);
  auto *store=builder.CreateCall(write,{ConstantPointerNull::get(builder.getPtrTy())});
  store->addParamAttr(0,Attribute::get(context,Attribute::ElementType,builder.getInt64Ty()));
  assert(!ebpfos::sourceAssemblyPreservesValues(*store));++count;
  auto *alternative=InlineAsm::get(memorySignature,"movq $0,%rax","rm",true);
  assert(!ebpfos::sourceAssemblyPreservesValues(*builder.CreateCall(alternative,{ConstantPointerNull::get(builder.getPtrTy())})));++count;
  auto *barrier=InlineAsm::get(signature,"","",true);
  auto *bundled=builder.CreateCall(signature,barrier,{}, {OperandBundleDef("unknown.writer",ArrayRef<Value *>{})});
  assert(ebpfos::sourceCallNeedsWriterProof(*bundled));++count;
  auto *intel=InlineAsm::get(signature,"nop","",true,false,InlineAsm::AD_Intel);
  assert(!ebpfos::sourceAssemblyPreservesValues(*builder.CreateCall(intel)));++count;
  auto *aligned=InlineAsm::get(signature,"nop","",true,true);
  assert(!ebpfos::sourceAssemblyPreservesValues(*builder.CreateCall(aligned)));++count;
  builder.CreateRetVoid();assert(!verifyModule(module,&errs()));
  std::string before,after;raw_string_ostream a(before),b(after);module.print(a,nullptr);a.flush();
  for(auto &block:*function)for(auto &instruction:block)if(auto *call=dyn_cast<CallBase>(&instruction))
    ebpfos::sourceCallNeedsWriterProof(*call);
  module.print(b,nullptr);b.flush();assert(before==after);
  module.setTargetTriple("bpf");
  assert(!ebpfos::sourceAssemblyPreservesValues(*read));++count;
  outs()<<"SOURCE_ASSEMBLY_VALUE_EFFECT_CONTROLS "<<count<<"\n";
}
