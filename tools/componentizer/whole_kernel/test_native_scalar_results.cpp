// SPDX-License-Identifier: GPL-2.0-only
#include "native_scalar_results.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc==4 && StringRef(argv[1])=="--rewrite") {
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  auto count=ebpfos::normalizeNarrowScalarResults(*module);
  if(verifyModule(*module,&errs()) || ebpfos::normalizeNarrowScalarResults(*module))return 2;
  std::error_code ec;raw_fd_ostream out(argv[3],ec,sys::fs::OF_None);if(ec)return 3;
  WriteBitcodeToFile(*module,out);outs()<<"normalized_native_results="<<count<<'\n';return 0;
 }
 if(argc!=1)return 1;
 outs()<<"case,normalized,idempotent\n";
 for(unsigned bits:{1,8,16,32,64})for(unsigned mode=0;mode<6;++mode) {
  LLVMContext context;Module module("result-width",context);module.setTargetTriple("bpfel");
  auto *type=IntegerType::get(context,bits);
  auto *callee=Function::Create(FunctionType::get(type,{},false),GlobalValue::ExternalLinkage,"external",module);
  if(mode!=1)callee->setSection(".ksyms");
  if(mode!=2)callee->setMetadata("ebpfos.native.entry",MDNode::get(context,{}));
  if(mode==4) {
   IRBuilder<> body(BasicBlock::Create(context,"entry",callee));
   body.CreateRet(ConstantInt::get(type,0));
  }
  auto *root=Function::Create(callee->getFunctionType(),GlobalValue::ExternalLinkage,"root",module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",root));
  auto *call=builder.CreateCall(callee);
  if(mode==5)call->setTailCallKind(CallInst::TCK_MustTail);
  builder.CreateRet(mode==3?static_cast<Value *>(ConstantInt::get(type,0)):call);
  bool expected=bits<32 && (mode==0 || mode==2);
  unsigned count=ebpfos::normalizeNarrowScalarResults(module);
  assert(count==unsigned(expected));assert(!verifyModule(module,&errs()));
  assert(ebpfos::normalizeNarrowScalarResults(module)==0);
  if(expected) {
   auto *mask=dyn_cast<CallInst>(root->back().getTerminator()->getOperand(0));assert(mask);
   assert(cast<InlineAsm>(mask->getCalledOperand())->getAsmString()=="$0 &= "+std::to_string((1u<<bits)-1));
   assert(mask->getArgOperand(0)==call && call->getCalledFunction()==callee);
   assert(callee->getReturnType()==type && call->getType()==type && mask->getType()==type);
  }
  outs()<<"i"<<bits<<"-mode"<<mode<<','<<count<<",1\n";
 }
 for(unsigned bits:{1,8,16,32,64})for(unsigned mode=0;mode<3;++mode) {
  LLVMContext context;Module module("indirect-result",context);module.setTargetTriple("bpfel");
  auto *type=IntegerType::get(context,bits);
  auto *signature=FunctionType::get(type,{},false);
  auto *root=Function::Create(FunctionType::get(type,{PointerType::getUnqual(context)},false),
      GlobalValue::ExternalLinkage,"root",module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",root));
  Value *target=root->getArg(0);
  if(mode==1)target=ConstantExpr::getIntToPtr(builder.getInt64(5),PointerType::getUnqual(context));
  auto *call=builder.CreateCall(signature,target);
  builder.CreateRet(mode==2?static_cast<Value *>(ConstantInt::get(type,0)):call);
  unsigned count=ebpfos::normalizeNarrowScalarResults(module);
  assert(count==unsigned(bits<32 && mode==0));assert(!verifyModule(module,&errs()));
  assert(ebpfos::normalizeNarrowScalarResults(module)==0);
  assert(call->getCalledOperand()==target && call->getFunctionType()==signature);
  outs()<<"indirect-i"<<bits<<"-mode"<<mode<<','<<count<<",1\n";
 }
}
