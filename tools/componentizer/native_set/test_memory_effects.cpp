// SPDX-License-Identifier: GPL-2.0-only
#include "memory_effects.h"
#include "../idioms/native_memory_effects.h"
#include "../static_calls/pass.cpp"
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
  auto *wordArgument=FunctionType::get(Type::getVoidTy(context),{Type::getInt64Ty(context)},false);
  assert(actual.addressableMemoryReadOnly("native_write_cr3",wordArgument));
  assert(!actual.addressableMemoryFree("native_write_cr3",wordArgument));
  assert(!actual.addressableMemoryReadOnly("native_write_cr3",nothing));
  assert(!actual.scalarMemory("native_write_cr3",wordArgument));
  outs()<<"actual retained provider: 10 controls pass\n";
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
define weak void @weak_pure() { ret void }
define available_externally void @cached_pure() { ret void }
define weak void @weak_read(ptr %p) { %x = load i64, ptr %p
  ret void }
define void @cpu_state() { call void asm sideeffect "cli", "~{memory}"()
  ret void }
define void @load() { %x = load volatile i64, ptr @cell
  ret void }
define void @atomic_load() { %x = load atomic i64, ptr @cell seq_cst, align 8
  ret void }
define void @ordering() { fence seq_cst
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
define void @translation(i64 %value) {
  call void asm sideeffect "movq $0, %cr3", "r,~{memory}"(i64 %value)
  ret void }
define void @indirect_output(ptr %slot) {
  call void asm sideeffect "nop", "=*m,~{memory}"(ptr elementtype(i64) %slot)
  ret void }
define void @fixed_io(ptr %input, ptr %output) {
  %value = load volatile i64, ptr %input
  %short = trunc i64 %value to i32
  %next = getelementptr i8, ptr %output, i64 8
  store volatile i32 %short, ptr %next
  ret void }
define void @single_read(ptr %input) {
  %value = load volatile i64, ptr %input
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
  for(auto name:{"pure","cpu_state","load","atomic_load","ordering","assembly_read"})
    assert(synthetic.addressableMemoryReadOnly(name,nothing));
  for(auto name:{"store","atomic","opaque","assembly_write","unknown_assembly",
                 "temporary_stack","external","absent"})
    assert(!synthetic.addressableMemoryReadOnly(name,nothing));
  assert(synthetic.addressableMemoryReadOnly("translation",wordArgument));
  assert(!synthetic.addressableMemoryFree("translation",wordArgument));
  auto *onePointer=FunctionType::get(Type::getVoidTy(context),{PointerType::get(context,0)},false);
  assert(!synthetic.addressableMemoryReadOnly("indirect_output",onePointer));
  assert(synthetic.addressableMemoryReadOnly("single_read",onePointer));
  for(StringRef name:{"weak_pure","cached_pure"}) {
    assert(!synthetic.addressableMemoryFree(name,nothing));
    assert(!synthetic.addressableMemoryReadOnly(name,nothing));
    assert(!synthetic.scalarMemory(name,nothing));
  }
  assert(!synthetic.scalarMemory("weak_read",onePointer));
  assert(!synthetic.addressableMemoryReadOnly("weak_read",onePointer));
  outs()<<"replaceable retained provider bodies: 8 controls pass\n";
  auto single=synthetic.scalarMemory("single_read",onePointer);
  assert(single && single->size()==1 && (*single)[0].reads && !(*single)[0].writes);
  outs()<<"Read-only source/MC effects retain unknown reads; stores, opaque calls, scratch stack, indirect outputs and wrong ABI refuse: pass\n";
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
  // Source summaries are captured while the actual body still exists. They
  // preserve the absence of writes separately from LLVM's ordering attributes.
  SMDiagnostic sourceDiagnostic;
  auto original=parseIRFile(file,sourceDiagnostic,context);assert(original);
  for(auto name:{"pure","cpu_state","load","atomic_load","ordering","assembly_read","translation","single_read"}) {
    auto *body=original->getFunction(name);
    auto fact=ebpfos::native_set::originalAddressableMemoryReads(*body);
    if(!fact || *fact!=bool(StringRef(name)!="pure" && StringRef(name)!="cpu_state"))
      errs()<<"source effect control "<<name<<" exact="<<body->hasExactDefinition()
            <<" fact="<<(fact ? (*fact ? "reads" : "no reads") : "refused")<<"\n";
    assert(fact && *fact==bool(StringRef(name)!="pure" && StringRef(name)!="cpu_state"));
  }
  for(auto name:{"store","atomic","opaque","assembly_write","unknown_assembly",
      "temporary_stack","external","indirect_output","fixed_io","escaping","dynamic","hidden_write","code_bits"})
    assert(!ebpfos::native_set::originalAddressableMemoryReads(*original->getFunction(name)));
  auto calls=parseAssemblyString(R"IR(
@cell = global i64 0
declare void @unknown() memory(none)
declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1) memory(none)
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture)
declare void @llvm.assume(i1)
declare void @llvm.write_register.i64(metadata, i64)
@strong = internal alias void (), ptr @leaf_read
@weak = weak alias void (), ptr @leaf_read
define internal void @leaf_read() { %v = load volatile i64, ptr @cell
  ret void }
define internal void @leaf_write() memory(none) { store i64 1, ptr @cell
  ret void }
define internal void @leaf_pure() { ret void }
define void @unknown_none() { call void @unknown() memory(none)
  ret void }
define void @unknown_read() { call void @unknown() memory(read)
  ret void }
define void @hidden_writer() { call void @leaf_write() memory(read)
  ret void }
define void @reader() { call void @leaf_read()
  ret void }
define void @empty() { call void @leaf_pure()
  ret void }
define void @strong_reader() { call void @strong()
  ret void }
define void @weak_reader() { call void @weak() memory(none)
  ret void }
define void @indirect(ptr %f) { call void %f() memory(none)
  ret void }
define void @copy(ptr %a, ptr %b) { call void @llvm.memcpy.p0.p0.i64(ptr %a, ptr %b, i64 8, i1 false) memory(none)
  ret void }
define void @phase(ptr %a) { call void @llvm.lifetime.start.p0(i64 8, ptr %a)
  ret void }
define void @register_write(i64 %v) { call void @llvm.write_register.i64(metadata !{!"rsp\00"}, i64 %v)
  ret void }
define void @assumption(i1 %v) { call void @llvm.assume(i1 %v)
  ret void }
define internal void @cycle() { call void @cycle()
  ret void }
)IR",sourceDiagnostic,context);assert(calls);
  {
    std::error_code saved;raw_fd_ostream out((folder/"source-calls.ll").string(),saved);assert(!saved);
    calls->print(out,nullptr);
  }
  for(StringRef name:{"unknown_none","unknown_read","hidden_writer","weak_reader","indirect","copy","phase","register_write"})
    assert(!ebpfos::native_set::originalAddressableMemoryReads(*calls->getFunction(name)));
  for(StringRef name:{"reader","strong_reader","empty","cycle","assumption"}) {
    auto result=ebpfos::native_set::originalAddressableMemoryReads(*calls->getFunction(name));
    assert(result && *result==(name=="reader" || name=="strong_reader" || name=="assumption"));
  }
  outs()<<"closed source call effects: 13 controls pass; ordinary attributes and replacement bindings do not close writers\n";
  auto *pure=original->getFunction("pure");
  pure->setLinkage(GlobalValue::WeakAnyLinkage);
  assert(!ebpfos::native_set::originalAddressableMemoryReads(*pure));
  pure->setLinkage(GlobalValue::ExternalLinkage);
  pure->setMetadata("ebpfos.binding",MDNode::get(context,{}));
  assert(!ebpfos::native_set::originalAddressableMemoryReads(*pure));
  pure->setMetadata("ebpfos.binding",nullptr);
  pure->deleteBody();
  assert(!ebpfos::native_set::originalAddressableMemoryReads(*pure));
  outs()<<"original source effects: 24 complete-body, read, write, native-address, frame, declaration, weak and binding controls pass\n";
  // Segment-state instructions are proved only inside a complete body with
  // no source stores. The general source ASM policy stays conservative.
  unsigned segmentControls=0;
  auto segment=[&](StringRef text,bool expected) {
    auto *body=Function::Create(nothing,GlobalValue::ExternalLinkage,
      "segment_control_"+std::to_string(segmentControls++),*original);
    IRBuilder<> build(BasicBlock::Create(context,"entry",body));
    auto *assembly=InlineAsm::get(nothing,text,"~{memory},~{rax},~{rbx},~{rcx}",true);
    auto *call=build.CreateCall(assembly);build.CreateRetVoid();
    assert(ebpfos::native_set::originalSegmentStateOnly(*call)==expected);
    auto fact=ebpfos::native_set::originalAddressableMemoryReads(*body);
    assert(bool(fact)==expected);
    if(text=="swapgs")assert(fact && *fact && !ebpfos::assemblyMemoryEffects(*call));
  };
  for(StringRef text:{"swapgs","rdfsbase %eax","rdfsbase %rax","rdgsbase %eax","rdgsbase %rax",
      "wrfsbase %eax","wrfsbase %rax","wrgsbase %eax","wrgsbase %rax",
      "swapgs; rdgsbase %rax; swapgs"})segment(text,true);
  for(StringRef text:{"swapgs; movq %rax,%gs:(%rbx)","wrgsbase %rax; movq %rcx,%gs:(%rbx)",
      "swapgs; swapgs; movq %rax,%gs:(%rbx)","swapgs; movq %rax,(%rbx)",
      "swapgs; movq %gs:(%rbx),%rax","swapgs; callq target","swapgs; jmp *%rax",
      "lock; swapgs","swapgs; .byte 0x0f","swapgs; .p2align 4,0",
      "swapgs; .pushsection .data; .quad target; .popsection"})segment(text,false);
  outs()<<"segment-state native body controls: "<<segmentControls<<" pass; general ASM effects remain open\n";
  // Consumers require a native declaration with the matching native entry,
  // exact physical call ABI and an empty producer marker.
  SMDiagnostic diagnostic;
  auto module=parseAssemblyString(R"IR(
declare !ebpfos.native.entry !0 !ebpfos.native.addressable-memory-free !1 void @operation() section ".ksyms"
define void @caller() { call void @operation()
  ret void }
!0 = !{!"source", !"operation", i32 1, i32 2}
!1 = !{!"closed-source-and-intrinsic-effects"}
)IR",diagnostic,context);
  if(!module)diagnostic.print("native effect control",errs());
  assert(module);
  auto *call=cast<CallInst>(&module->getFunction("caller")->front().front());
  auto *operation=module->getFunction("operation");
  assert(ebpfos::nativeAddressableMemoryFree(*call));
  assert(call->mayWriteToMemory() && !call->onlyReadsMemory());
  operation->setMetadata("ebpfos.native.addressable-memory-free",MDNode::get(context,{}));
  assert(!ebpfos::nativeAddressableMemoryFree(*call));
  operation->setMetadata("ebpfos.native.addressable-memory-free",ebpfos::nativeMemoryProof(context));
  assert(ebpfos::nativeAddressableMemoryFree(*call));
  operation->setMetadata("ebpfos.native.addressable-memory-free",nullptr);
  assert(!ebpfos::nativeAddressableMemoryFree(*call));
  operation->setMetadata("ebpfos.native.addressable-memory-read-only",ebpfos::nativeMemoryProof(context));
  assert(ebpfos::nativeAddressableMemoryReadOnly(*call));
  assert(call->mayWriteToMemory() && !call->onlyReadsMemory());
  operation->setMetadata("ebpfos.native.addressable-memory-read-only",MDNode::get(context,{
    ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),1))}));
  assert(!ebpfos::nativeAddressableMemoryReadOnly(*call));
  operation->setMetadata("ebpfos.native.addressable-memory-read-only",ebpfos::nativeMemoryProof(context));
  operation->setMetadata("ebpfos.native.addressable-memory-free",ebpfos::nativeMemoryProof(context));
  operation->setSection("");assert(!ebpfos::nativeAddressableMemoryFree(*call));
  assert(!ebpfos::nativeAddressableMemoryReadOnly(*call));
  operation->setSection(".ksyms");call->setCallingConv(CallingConv::Fast);
  assert(!ebpfos::nativeAddressableMemoryFree(*call));
  assert(!ebpfos::nativeAddressableMemoryReadOnly(*call));
  outs()<<"marker, declaration ABI and unchanged LLVM effects: 4 controls pass\n";
  auto reads=parseAssemblyString(R"IR(target triple = "x86_64-unknown-linux-gnu"
declare void @target()
declare !ebpfos.native.entry !0 !ebpfos.native.addressable-memory-read-only !1 !ebpfos.native.scalar-memory !2 void @reader(ptr) section ".ksyms"
define void @read_storage() {
  %data = alloca i64
  call void @reader(ptr %data)
  %code = alloca ptr
  store ptr @target, ptr %code
  call void @reader(ptr %code)
  ret void
}
!0 = !{!"source", !"reader", i32 1, i32 2}
!1 = !{!"closed-source-and-intrinsic-effects"}
!2 = !{!3}
!3 = !{i32 0, i64 0, i32 8, i1 true, i1 false}
)IR",diagnostic,context);
  assert(reads);
  reads->setDataLayout("e-m:e-p:64:64-i64:64-n8:16:32:64-S128");
  Analysis analysis(*reads,argv[1],false);IndirectAnalysis effects(analysis);
  unsigned inspected=0;
  for(auto &instruction:instructions(reads->getFunction("read_storage")))
    if(auto *read=dyn_cast<CallBase>(&instruction)) {
      assert(ebpfos::nativeAddressableMemoryReadOnly(*read));
      auto effect=effects.callEffects(read);
      assert(!effect.writes && effect.reads==bool(inspected++));
      assert(read->mayWriteToMemory());
    }
  assert(inspected==2);
  outs()<<"Precise native scalar reads keep data-only effects; observed code retains reads and LLVM ordering: pass\n";
}
