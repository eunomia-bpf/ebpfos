// SPDX-License-Identifier: GPL-2.0-only
#include "joined_writer_offsets.h"
#include "../whole_kernel/fixed_writer_addresses.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include <cstdio>
using namespace llvm;
int main() {
  unsigned checks=0;
  auto expect=[&](bool condition){++checks;if(!condition)std::abort();};
  for(unsigned form=0;form<10;++form) {
    LLVMContext context;Module module("writer joins",context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    auto *pointer=PointerType::get(context,0);
    auto *function=Function::Create(FunctionType::get(pointer,
        {pointer,pointer,Type::getInt1Ty(context),Type::getInt64Ty(context)},false),
        GlobalValue::ExternalLinkage,"test",module);
    auto *root=function->getArg(0);auto *flag=function->getArg(2);
    auto *entry=BasicBlock::Create(context,"entry",function);IRBuilder<> builder(entry);
    Value *left=root,*right=builder.CreateGEP(builder.getInt8Ty(),root,builder.getInt64(8));
    if(form==3)right=function->getArg(1);
    if(form==4)right=ConstantPointerNull::get(pointer);
    if(form==5)right=builder.CreateLoad(pointer,root);
    if(form==6)right=builder.CreateIntToPtr(function->getArg(3),pointer);
    if(form==8) {
      left=builder.CreateGEP(builder.getInt8Ty(),root,builder.getInt64(INT64_MAX));
      left=builder.CreateGEP(builder.getInt8Ty(),left,builder.getInt64(8));
    }
    if(form==9)for(unsigned i=0;i<257;++i)
      left=builder.CreateGEP(builder.getInt8Ty(),left,builder.getInt64(1));
    Value *join=builder.CreateSelect(flag,left,right);
    if(form==1)join=builder.CreateGEP(builder.getInt8Ty(),join,builder.getInt64(4));
    if(form==2)join=builder.CreateSelect(flag,join,
        builder.CreateGEP(builder.getInt8Ty(),root,builder.getInt64(16)));
    if(form==7) {
      auto *loop=BasicBlock::Create(context,"loop",function);
      auto *exit=BasicBlock::Create(context,"exit",function);
      builder.CreateBr(loop);builder.SetInsertPoint(loop);
      auto *phi=builder.CreatePHI(pointer,2);phi->addIncoming(root,entry);
      phi->addIncoming(builder.CreateGEP(builder.getInt8Ty(),phi,builder.getInt64(8)),loop);
      builder.CreateCondBr(flag,loop,exit);builder.SetInsertPoint(exit);join=phi;
    }
    builder.CreateRet(join);expect(!verifyModule(module,&errs()));
    auto range=ebpfos::joinedWriterOffsets(join);
    auto addresses=writer_diagnostic::fixedAddresses(join);
    expect(bool(range)==(form<3));expect(bool(addresses)==(form<3));
    if(form<3) {
      expect(range->root==root && addresses->root==root);
      expect(range->offsets.low==(form==1 ? 4 : 0));
      expect(range->offsets.high==(form==2 ? 16 : form==1 ? 12 : 8));
      expect(addresses->offsets.size()==(form==2 ? 3 : 2));
    }
  }
  std::printf("JOINED_WRITER_OFFSETS checks=%u\n",checks);
}
