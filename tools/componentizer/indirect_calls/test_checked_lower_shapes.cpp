// SPDX-License-Identifier: GPL-2.0-only
// Unknown wide call prototypes stay unchanged, without reading VOID as a
// FUNC_PROTO or emitting an unchecked scalar dispatcher.
#include "../static_calls/pass.cpp"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include <fstream>
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  LLVMContext c;Module module("unknown-wide-prototypes",c);
  module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  auto *pointer=PointerType::getUnqual(c);SmallVector<CallInst *> sites;
  for(unsigned shape=0;shape<2;++shape) {
    auto *f=Function::Create(FunctionType::get(Type::getVoidTy(c),{pointer},false),
      GlobalValue::ExternalLinkage,"untyped_"+std::to_string(shape),module);
    SmallVector<Type *> parameters(5,shape ? (Type *)pointer : Type::getInt64Ty(c));
    SmallVector<Value *> arguments;for(auto *p:parameters)arguments.push_back(Constant::getNullValue(p));
    IRBuilder<> b(BasicBlock::Create(c,"entry",f));
    sites.push_back(b.CreateCall(FunctionType::get(Type::getVoidTy(c),parameters,false),f->getArg(0),arguments));
    b.CreateRetVoid();
  }
  auto bytes=[&] {
    std::string bytes;raw_string_ostream out(bytes);WriteBitcodeToFile(module,out);return bytes;
  };
  auto before=bytes();ModuleAnalysisManager analyses;RegisteredCheckedIndirectLower automatic;
  unsetenv("EBPFOS_NATIVE_SET");
  if(!automatic.run(module,analyses).areAllPreserved() || bytes()!=before)return 1;
  // The no-export path must not read BTF or even create debug metadata.
  std::string empty=std::string(argv[3])+".no-checked-entries";
  for(auto declarations:{"", "NATIVE_FUNCTION(unrelated, unrelated, 0)\n",
      "NATIVE_FUNCTION(other_source, __ebpfos_checked_p1, 0)\n"}) {
    {std::ofstream out(empty);out<<declarations;}
    setenv("EBPFOS_NATIVE_SET",empty.c_str(),1);
    setenv("EBPFOS_STATIC_CALL_BTF","not-read",1);setenv("EBPFOS_TYPE_BTF","not-read",1);
    if(!automatic.run(module,analyses).areAllPreserved() || bytes()!=before)return 1;
  }
  CheckedIndirectLower pass;auto report=pass.lower(module,argv[1],argv[2],argv[3]);
  if(report.getInteger("advanced_calls")!=0 || report.getInteger("advanced_addresses")!=0 || verifyModule(module,&errs()))return 1;
  for(auto *call:sites)if(call->getCalledOperand()!=call->getFunction()->getArg(0))return 1;
  outs()<<"unknown_wide_shapes=2 unchanged=2 automatic_noops=4 byte_identical=1 llvm_valid=1\n";
}
