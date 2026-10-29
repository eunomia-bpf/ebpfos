// SPDX-License-Identifier: GPL-2.0-only
// Real BTF and LLVM API checks: wrong-width/signed/pointer/arity contracts
// cannot acquire a descriptor ID, and an image table overrides stale IDs.
#include "koperation_bindings.cpp"
#include "../plan/koperation_binding.h"
#include "llvm/IR/Verifier.h"
#include <cstdio>
#include <sys/wait.h>
#include <sys/resource.h>
#include <unistd.h>

int main(int argc, char **argv) {
  if (argc != 2) return 2;
  struct btf *types = btf__new_empty();
  unsigned word = btf__add_int(types, "unsigned long", 8, 0);
  unsigned half = btf__add_int(types, "half", 4, 0);
  unsigned signedWord = btf__add_int(types, "signed_word", 8, BTF_INT_SIGNED);
  unsigned pointer = btf__add_ptr(types, word);
  unsigned qualified = btf__add_typedef(types, "qualified", btf__add_const(types, word));
  unsigned shortWord = btf__add_int(types, "short_word", 2, 0);
  auto record = [&](const char *name, unsigned size, unsigned baseType, unsigned offset) {
    unsigned id = btf__add_struct(types, name, size);
    if (btf__add_field(types, "limit", shortWord, 0, 0) ||
        btf__add_field(types, "base", baseType, offset, 0)) std::abort();
    return btf__add_ptr(types, id);
  };
  unsigned descriptor = record("arbitrary_record_name", 10, word, 16);
  unsigned paddedDescriptor = record("padded_record", 16, word, 64);
  unsigned signedDescriptor = record("signed_record", 10, signedWord, 16);
  auto function = [&](const char *name, unsigned result,
                      std::initializer_list<unsigned> args) {
    int proto = btf__add_func_proto(types, result);
    for (unsigned arg : args)
      if (btf__add_func_param(types, "arg", arg)) std::abort();
    return btf__add_func(types, name, BTF_FUNC_GLOBAL, proto);
  };
  unsigned cpuid = function("bpf_ebpfos_kop_cpuid", qualified, {half, half, pointer});
  unsigned bit64 = function("bpf_ebpfos_kop_bit64", word, {pointer, word});
  unsigned recordFunction = function("bpf_ebpfos_kop_lidt64", word, {descriptor});
  unsigned paddedFunction = function("padded_function", word, {paddedDescriptor});
  unsigned signedFunction = function("signed_function", word, {signedDescriptor});
  unsigned localBitCarry = function("bpf_ebpfos_kop_local_bit64_carry", word, {pointer, word});
  unsigned localBitToggle = function("bpf_ebpfos_kop_local_btc64", word, {pointer, word});
  function("bpf_ebpfos_kop_rdtsc", signedWord, {});
  unsigned wrongWidth = function("bpf_ebpfos_kop_pushf64", half, {});
  unsigned current = function("bpf_ebpfos_kop_current_task", pointer, {});
  unsigned sixth = function("bpf_ebpfos_kop_native_argument6", word, {});
  unsigned frame = function("bpf_ebpfos_kop_frame_address0", word, {});
  unsigned address = function("bpf_ebpfos_kop_return_address0", word, {});
  __u32 bytes;
  auto *data = btf__raw_data(types, &bytes);
  FILE *file = std::fopen(argv[1], "wb");
  if (!file || std::fwrite(data, 1, bytes, file) != bytes || std::fclose(file)) return 3;
  btf__free(types);
  ebpfos::BTF image(argv[1]);
  if (!image.data) return 4;
  unsigned checks = 0;
  auto expect = [&](bool actual, bool wanted) { ++checks; if (actual != wanted) std::abort(); };
  expect(koperation_data::matchesDescriptorAbi(image, cpuid, "u64(u32,u32,u64*)"), true);
  expect(koperation_data::matchesDescriptorAbi(image, bit64, "u64(u64*,u64)"), true);
  expect(koperation_data::matchesDescriptorAbi(image, recordFunction, "u64(struct10{0:u16;2:u64}*)"), true);
  expect(koperation_data::matchesDescriptorAbi(image, paddedFunction, "u64(struct10{0:u16;2:u64}*)"), false);
  expect(koperation_data::matchesDescriptorAbi(image, signedFunction, "u64(struct10{0:u16;2:u64}*)"), false);
  for (StringRef abi : {"u64(struct9{0:u16;2:u64}*)", "u64(struct10{0:u16;3:u64}*)",
                       "u64(struct10{0:u32;2:u64}*)", "u64(struct10{0:u16}*)",
                       "u64(struct10{0:u16;2:u64})", "u64(struct10{bad:u16;2:u64}*)"})
    expect(koperation_data::matchesDescriptorAbi(image, recordFunction, abi), false);
  for (StringRef abi : {"u32(u64*,u64)", "u64(u32*,u64)", "u64(u64*,u32)",
                        "u64(u64,u64)", "u64(u64*)"})
    expect(koperation_data::matchesDescriptorAbi(image, bit64, abi), false);
  for (StringRef abi : {"u32(u32,u32,u64*)", "u64(u64,u32,u64*)",
                        "u64(u32,u32,u32*)", "u64(u32,u32,u64)",
                        "u64(u32,u32)", "u64(u32,u32,u64*)suffix"})
    expect(koperation_data::matchesDescriptorAbi(image, cpuid, abi), false);
  setenv("EBPFOS_TYPE_BTF", argv[1], 1);
  setenv("P_X86_KOP_CPUID_BTF_ID", "777", 1);
  setenv("P_X86_KOP_PUSHF64_BTF_ID", "777", 1);
  LLVMContext context;
  Module module("binding-test", context);
  ModuleAnalysisManager analyses;
  Bind().run(module, analyses);
  expect(koperation_data::descriptorId(module, "cpuid") == cpuid, true);
  expect(koperation_data::descriptorId(module, "native_argument6") == sixth, true);
  expect(koperation_data::descriptorId(module, "lidt64") == recordFunction, true);
  expect(koperation_data::descriptorId(module, "bit64") == bit64, true);
  expect(koperation_data::descriptorId(module, "local_bit64_carry") == localBitCarry, true);
  expect(koperation_data::descriptorId(module, "local_btc64") == localBitToggle, true);
  expect(koperation_data::descriptorId(module, "pushf64") == 0, true);
  expect(koperation_data::descriptorId(module, "rdtsc") == 0, true);
  expect(koperation_data::descriptorId(module, "current_task") == 0, true);
  // Re-running must replace the table, not append duplicate records.
  Bind().run(module, analyses);
  expect(module.getNamedMetadata("ebpfos.koperation.bindings")->getNumOperands() == 8, true);
  auto retain=[&](Module &target,StringRef name,unsigned id) {
    target.getOrInsertNamedMetadata("ebpfos.koperation.bindings")->addOperand(
        MDNode::get(context,{MDString::get(context,name),ConstantAsMetadata::get(
            ConstantInt::get(Type::getInt32Ty(context),id))}));
  };
  retain(module,"current_task",current);
  Bind(true).run(module,analyses);
  expect(koperation_data::descriptorId(module,"current_task")==current,true);
  expect(koperation_data::descriptorId(module,"native_argument6")==sixth,true);
  expect(koperation_data::descriptorId(module,"cpuid")==cpuid,true);
  Module absent("no-producer",context);
  Bind(true).run(absent,analyses);
  expect(koperation_data::descriptorId(absent,"current_task")==0,true);
  for(auto entry:{std::make_pair("cpuid",777U),std::make_pair("pushf64",wrongWidth)}) {
    pid_t child=fork();if(child<0)std::abort();
    if(!child){struct rlimit limit={0,0};if(setrlimit(RLIMIT_CORE,&limit))_exit(2);Module invalid("invalid-retained-binding",context);retain(invalid,entry.first,entry.second);Bind(true).run(invalid,analyses);_exit(0);}
    int status=0;if(waitpid(child,&status,0)!=child)std::abort();
    expect(WIFSIGNALED(status)&&WTERMSIG(status)==SIGABRT,true);
  }
  // The image linker can make an instruction available after source lowering.
  // Completion must finish depth-zero snapshots without running CPU producers.
  for(auto intrinsic:{Intrinsic::returnaddress,Intrinsic::frameaddress})
    for(unsigned form=0;form<5;++form) {
      if(intrinsic==Intrinsic::returnaddress && form==4)continue;
      Module late("late-image-frame",context);
      late.setDataLayout(form==3 ? "e-p:32:32":"e-p:64:64");
      auto *result=PointerType::get(context,form==4?1:0);
      auto *owner=Function::Create(FunctionType::get(result,false),
          GlobalValue::ExternalLinkage,"snapshot",late);
      owner->setMemoryEffects(MemoryEffects::none());
      IRBuilder<> builder(BasicBlock::Create(context,"entry",owner));
      auto *declaration=intrinsic==Intrinsic::frameaddress ?
          Intrinsic::getDeclaration(&late,intrinsic,{result}):
          Intrinsic::getDeclaration(&late,intrinsic);
      builder.CreateRet(builder.CreateCall(declaration,builder.getInt32(form==1?1:form==2?255:0)));
      Bind(true).run(late,analyses);
      unsigned operations=0,remaining=0;
      for(Instruction &instruction:instructions(owner))if(auto *call=dyn_cast<CallBase>(&instruction)) {
        if(call->getMetadata("ebpfos.koperation.func")) {
          ++operations;expect(call->getType()->isIntegerTy(64),true);
          expect(ebpfos::koperationFunction(*call)==(intrinsic==Intrinsic::frameaddress?frame:address),true);
          expect(ebpfos::readOnlyKoperation(*call),true);
        }
        if(auto *original=dyn_cast<IntrinsicInst>(call))remaining+=original->getIntrinsicID()==intrinsic;
      }
      expect(operations==unsigned(form==0),true);
      expect(remaining==unsigned(form!=0),true);
      expect(owner->getMemoryEffects()==(form==0?MemoryEffects::unknown():MemoryEffects::none()),true);
      expect(koperation_data::descriptorId(late,"current_task")==0,true);
      expect(!verifyModule(late,&errs()),true);
      Bind(true).run(late,analyses);
      unsigned repeated=0;
      for(Instruction &instruction:instructions(owner))if(auto *call=dyn_cast<CallBase>(&instruction))
        repeated+=bool(call->getMetadata("ebpfos.koperation.func"));
      expect(repeated==operations,true);
    }
  std::printf("BTF_BINDINGS checks=%u real_btf=1 stale_id_ignored=1\n", checks);
  return 0;
}
