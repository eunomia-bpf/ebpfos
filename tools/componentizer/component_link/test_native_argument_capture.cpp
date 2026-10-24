// SPDX-License-Identifier: GPL-2.0-only
// Emit load-only KVM controls for raw native-register capture.
#include "../plan/koperation_emitter.h"
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/IR/Verifier.h>
int main(int argc,char **argv) {
 if(argc!=3)return 2;auto *types=btf__parse(argv[1],nullptr);if(libbpf_get_error(types))return 3;
 int id=btf__find_by_name_kind(types,"bpf_ebpfos_kop_native_argument6",BTF_KIND_FUNC);if(id<=0)return 4;
 using namespace llvm;
 for(StringRef name:{"scalar","prefix-branch","preceding-call","repeated-capture","dereference"}){
  LLVMContext c;Module m(name,c);m.setTargetTriple("bpf");m.setDataLayout("e-p:64:64");
  auto *license=new GlobalVariable(m,ArrayType::get(Type::getInt8Ty(c),4),true,GlobalValue::ExternalLinkage,ConstantDataArray::getString(c,"GPL"),"_license");license->setSection("license");
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::get(c,0)},false),GlobalValue::ExternalLinkage,"root",m);f->setSection("syscall");
  IRBuilder<> b(BasicBlock::Create(c,"entry",f));Value *prior=nullptr;
  if(name=="prefix-branch") {
   auto *input=new GlobalVariable(m,b.getInt64Ty(),false,GlobalValue::ExternalLinkage,b.getInt64(1),"probe_input");
   auto *x=b.CreateLoad(b.getInt64Ty(),input);x->setVolatile(true);
   auto *yes=BasicBlock::Create(c,"odd",f),*no=BasicBlock::Create(c,"even",f),*merge=BasicBlock::Create(c,"merge",f);
   b.CreateCondBr(b.CreateICmpNE(b.CreateAnd(x,b.getInt64(1)),b.getInt64(0)),yes,no);
   b.SetInsertPoint(yes);auto *a=b.CreateMul(x,b.getInt64(37));b.CreateBr(merge);
   b.SetInsertPoint(no);auto *z=b.CreateUDiv(x,b.getInt64(3));b.CreateBr(merge);
   b.SetInsertPoint(merge);auto *phi=b.CreatePHI(b.getInt64Ty(),2);phi->addIncoming(a,yes);phi->addIncoming(z,no);prior=phi;
  }
  if(name=="preceding-call")prior=b.CreateCall(FunctionType::get(b.getInt64Ty(),false),ConstantExpr::getIntToPtr(b.getInt64(5),b.getPtrTy()));
  Value *v=koperation_data::emitKoperation(b,id,id,{},64,true);
  if(prior)v=b.CreateXor(v,prior);
  if(name=="repeated-capture")v=b.CreateXor(v,koperation_data::emitKoperation(b,id,id,{},64,true));
  if(name=="dereference")v=b.CreateLoad(b.getInt64Ty(),b.CreateIntToPtr(v,b.getPtrTy()));
  b.CreateRet(v);if(verifyModule(m,&errs()))return 5;std::error_code error;raw_fd_ostream out(std::string(argv[2])+"/"+name.str()+".bc",error,sys::fs::OF_None);if(error)return 6;WriteBitcodeToFile(m,out);
 }
}
