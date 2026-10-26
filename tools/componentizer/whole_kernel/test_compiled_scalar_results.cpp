// SPDX-License-Identifier: GPL-2.0-only
#include "native_scalar_results.h"
#include "llvm/IR/Verifier.h"
#include <cassert>
using namespace llvm;
int main() {
 outs()<<"case,normalized,idempotent\n";
 for(unsigned bits:{1,8,16,32,64})for(unsigned mode=0;mode<7;++mode) {
  LLVMContext context;Module module("compiled-result-width",context);module.setTargetTriple("bpfel");
  auto *type=IntegerType::get(context,bits);auto *word=Type::getInt64Ty(context);
  auto *callee=Function::Create(FunctionType::get(type,{word},false),
      mode==4?GlobalValue::InternalLinkage:GlobalValue::ExternalLinkage,"source",module);
  if(mode!=0)callee->addRetAttr(mode==2?Attribute::SExt:Attribute::ZExt);
  if(mode==6)callee->setSection(".ksyms");
  if(mode==0 || mode==3 || mode==4) {
   IRBuilder<> body(BasicBlock::Create(context,"entry",callee));
   body.CreateRet(body.CreateTruncOrBitCast(callee->getArg(0),type));
  }
  auto *data=new GlobalVariable(module,ArrayType::get(Type::getInt8Ty(context),256),false,
      GlobalValue::ExternalLinkage,ConstantAggregateZero::get(ArrayType::get(Type::getInt8Ty(context),256)),"data");
  auto *root=Function::Create(FunctionType::get(word,{word},false),GlobalValue::ExternalLinkage,"root",module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",root));auto *call=builder.CreateCall(callee,{root->getArg(0)});
  if(mode==5)builder.CreateRet(builder.CreateZExtOrBitCast(call,word));
  else {
   auto *index=builder.CreateZExtOrBitCast(call,word);
   auto *address=builder.CreateInBoundsGEP(data->getValueType(),data,{builder.getInt64(0),index});
   builder.CreateRet(builder.CreateZExt(builder.CreateLoad(builder.getInt8Ty(),address),word));
  }
  // Module kfunc declarations use the native ABI even without a vmlinux
  // entry-identity record; mode 6 now follows the same return-width rule.
  bool expected=bits<32 && (mode==1 || mode==2 || mode==3 || mode==6);
  auto linkage=callee->getLinkage();auto attrs=callee->getAttributes();
  unsigned count=ebpfos::normalizeNarrowScalarResults(module);assert(count==unsigned(expected));
  assert(!verifyModule(module,&errs()));assert(!ebpfos::normalizeNarrowScalarResults(module));
  assert(callee->getLinkage()==linkage && callee->getAttributes()==attrs && call->getCalledFunction()==callee);
  assert(callee->getReturnType()==type && call->getType()==type);
  module.setTargetTriple("x86_64");assert(!ebpfos::normalizeNarrowScalarResults(module));
  outs()<<"i"<<bits<<"-mode"<<mode<<','<<count<<",1\n";
 }
}
