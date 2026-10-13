// SPDX-License-Identifier: GPL-2.0-only
#include "memory_effects.h"
#include "../idioms/native_memory_effects.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/raw_ostream.h"
#include <cassert>
#include <filesystem>

using namespace llvm;
int main(int argc,char **argv) {
  assert(argc==3);
  LLVMContext context;
  auto *nothing=FunctionType::get(Type::getVoidTy(context),{},false);
  auto *scalar=FunctionType::get(Type::getInt64Ty(context),{},false);
  ebpfos::native_set::NativeMemoryEffects actual(argv[1]);
  assert(actual.addressableMemoryFree("native_irq_disable",nothing));
  assert(actual.addressableMemoryFree("native_irq_enable",nothing));
  assert(actual.addressableMemoryFree("native_read_cr4",scalar));
  assert(!actual.addressableMemoryFree("native_irq_enable",scalar));
  assert(!actual.addressableMemoryFree("native_read_msr_safe",nothing));
  assert(!actual.addressableMemoryFree("missing",nothing));
  outs()<<"actual retained provider: 6 controls pass\n";
  std::filesystem::path folder(argv[2]);
  std::filesystem::create_directories(folder/"kernel/ebpfos");
  auto file=(folder/"kernel/ebpfos/native_inline.o").string();
  std::error_code error;
  {
    raw_fd_ostream output(file,error);assert(!error);
    output<<R"IR(target triple = "x86_64-unknown-linux-gnu"
@cell = global i64 0
declare void @external()
define void @pure() { ret void }
define void @cpu_state() { call void asm sideeffect "cli", "~{memory}"()
  ret void }
define void @load() { %x = load volatile i64, ptr @cell
  ret void }
define void @store() { store i64 1, ptr @cell
  ret void }
define void @atomic() { %x = atomicrmw add ptr @cell, i64 1 seq_cst
  ret void }
define void @opaque() { call void @external()
  ret void }
define void @assembly_read() { call void asm sideeffect "movq (%rax), %rbx", "~{memory},~{rbx}"()
  ret void }
define void @assembly_write() { call void asm sideeffect "movq %rax, (%rbx)", "~{memory}"()
  ret void }
define void @unknown_assembly() { call void asm sideeffect ".byte 0x01", "~{memory}"()
  ret void }
define void @temporary_stack() { call void asm sideeffect "pushfq; popq %rax", "~{memory},~{rax}"()
  ret void }
define void @fixed_io(ptr %input, ptr %output) {
  %value = load volatile i64, ptr %input
  %short = trunc i64 %value to i32
  %next = getelementptr i8, ptr %output, i64 8
  store volatile i32 %short, ptr %next
  ret void }
define void @escaping(ptr %input, ptr %output) {
  %value = load i64, ptr %input
  store i64 %value, ptr %output
  %address = ptrtoint ptr %output to i64
  store i64 %address, ptr %input
  ret void }
define void @dynamic(ptr %input, ptr %output, i64 %offset) {
  %value = load i64, ptr %input
  %next = getelementptr i8, ptr %output, i64 %offset
  store i64 %value, ptr %next
  ret void }
define void @hidden_write(ptr %input, ptr %output) {
  %value = load i64, ptr %input
  store i64 %value, ptr %output
  store i64 1, ptr @cell
  ret void }
define void @code_bits(ptr %input, ptr %output) {
  store i64 ptrtoint (ptr @external to i64), ptr %output
  ret void }
)IR";
  }
  ebpfos::native_set::NativeMemoryEffects synthetic((folder/"vmlinux").c_str());
  for(auto name:{"pure","cpu_state"})assert(synthetic.addressableMemoryFree(name,nothing));
  for(auto name:{"load","store","atomic","opaque","assembly_read","assembly_write",
                 "unknown_assembly","temporary_stack","external","absent"})
    assert(!synthetic.addressableMemoryFree(name,nothing));
  outs()<<"memory accesses, incomplete bodies and stack effects: 12 controls pass\n";
  auto *pointer=PointerType::get(context,0);
  auto *pair=FunctionType::get(Type::getVoidTy(context),{pointer,pointer},false);
  auto fixed=synthetic.scalarMemory("fixed_io",pair);
  assert(fixed && fixed->size()==2);
  assert((*fixed)[0].argument==0 && (*fixed)[0].offset==0 && (*fixed)[0].bytes==8 &&
         (*fixed)[0].reads && !(*fixed)[0].writes);
  assert((*fixed)[1].argument==1 && (*fixed)[1].offset==8 && (*fixed)[1].bytes==4 &&
         !(*fixed)[1].reads && (*fixed)[1].writes);
  assert(!synthetic.scalarMemory("escaping",pair));
  auto *triple=FunctionType::get(Type::getVoidTy(context),{pointer,pointer,Type::getInt64Ty(context)},false);
  assert(!synthetic.scalarMemory("dynamic",triple));
  assert(!synthetic.scalarMemory("hidden_write",pair));
  assert(!synthetic.scalarMemory("code_bits",pair));
  for(auto name:{"atomic","opaque","unknown_assembly","temporary_stack"})
    assert(!synthetic.scalarMemory(name,nothing));
  assert(!synthetic.scalarMemory("fixed_io",nothing));
  outs()<<"complete fixed scalar accesses; escapes, code bits, dynamic/global/atomic/opaque/stack effects and ABI mismatch refuse: 12 controls pass\n";
  // Consumers require a native declaration with the matching native entry,
  // exact physical call ABI and an empty producer marker.
  SMDiagnostic diagnostic;
  auto module=parseAssemblyString(R"IR(
declare !ebpfos.native.entry !0 !ebpfos.native.addressable-memory-free !1 void @operation() section ".ksyms"
define void @caller() { call void @operation()
  ret void }
!0 = !{!"source", !"operation", i32 1, i32 2}
!1 = !{}
)IR",diagnostic,context);
  if(!module)diagnostic.print("native effect control",errs());
  assert(module);
  auto *call=cast<CallInst>(&module->getFunction("caller")->front().front());
  auto *operation=module->getFunction("operation");
  assert(ebpfos::nativeAddressableMemoryFree(*call));
  assert(call->mayWriteToMemory() && !call->onlyReadsMemory());
  operation->setMetadata("ebpfos.native.addressable-memory-free",nullptr);
  assert(!ebpfos::nativeAddressableMemoryFree(*call));
  operation->setMetadata("ebpfos.native.addressable-memory-free",MDNode::get(context,{}));
  operation->setSection("");assert(!ebpfos::nativeAddressableMemoryFree(*call));
  operation->setSection(".ksyms");call->setCallingConv(CallingConv::Fast);
  assert(!ebpfos::nativeAddressableMemoryFree(*call));
  outs()<<"marker, declaration ABI and unchanged LLVM effects: 4 controls pass\n";
}
