// SPDX-License-Identifier: GPL-2.0-only
#include "image_nonnull_arguments.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include <iostream>
using namespace llvm;
int main() {
 LLVMContext context;Module module("memory-intrinsic-arguments",context);
 module.setDataLayout("e-p:64:64");
 struct Case {Argument *argument;bool expected;};SmallVector<Case,32> cases;
 auto build=[&](StringRef name,const std::function<void(IRBuilder<> &,Function &)> &body,
                 bool expected,bool source=false) {
  auto *pointer=PointerType::get(context,0);
  auto *function=Function::Create(FunctionType::get(Type::getVoidTy(context),
      {pointer,pointer,Type::getInt1Ty(context),Type::getInt64Ty(context)},false),
      GlobalValue::ExternalLinkage,name,module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",function));body(builder,*function);
  if(!builder.GetInsertBlock()->getTerminator())builder.CreateRetVoid();
  cases.push_back({function->getArg(source ? 1:0),expected});
 };
 build("fill",[](auto &b,auto &f){b.CreateMemSet(f.getArg(0),b.getInt8(0),32,Align(8));},true);
 build("volatile_fill",[](auto &b,auto &f){b.CreateMemSet(f.getArg(0),b.getInt8(7),16,Align(8),true);},true);
 auto copy=[](auto &b,auto &f){b.CreateMemCpy(f.getArg(0),Align(8),f.getArg(1),Align(8),32);};
 build("copy_destination",copy,true);build("copy_source",copy,true,true);
 auto move=[](auto &b,auto &f){b.CreateMemMove(f.getArg(0),Align(8),f.getArg(1),Align(8),24);};
 build("move_destination",move,true);build("move_source",move,true,true);
 build("same_object_move",[](auto &b,auto &f){b.CreateMemMove(f.getArg(0),Align(8),f.getArg(0),Align(8),24);},true);
 build("interior_fill",[](auto &b,auto &f){auto *p=b.CreateGEP(b.getInt8Ty(),f.getArg(0),b.getInt64(8));b.CreateMemSet(p,b.getInt8(0),16,Align(8));},true);
 build("zero_fill",[](auto &b,auto &f){b.CreateMemSet(f.getArg(0),b.getInt8(0),b.getInt64(0),Align(8));},false);
 build("zero_copy",[](auto &b,auto &f){b.CreateMemCpy(f.getArg(0),Align(8),f.getArg(1),Align(8),b.getInt64(0));},false,true);
 build("zero_move",[](auto &b,auto &f){b.CreateMemMove(f.getArg(0),Align(8),f.getArg(1),Align(8),b.getInt64(0));},false);
 build("dynamic_fill",[](auto &b,auto &f){b.CreateMemSet(f.getArg(0),b.getInt8(0),f.getArg(3),Align(8));},false);
 build("dynamic_copy",[](auto &b,auto &f){b.CreateMemCpy(f.getArg(0),Align(8),f.getArg(1),Align(8),f.getArg(3));},false,true);
 build("too_wide",[](auto &b,auto &f){b.CreateMemSet(f.getArg(0),b.getInt8(0),64,Align(8));},false);
 build("negative_offset",[](auto &b,auto &f){auto *p=b.CreateGEP(b.getInt8Ty(),f.getArg(0),b.getInt64(-1));b.CreateMemSet(p,b.getInt8(0),8,Align(1));},false);
 build("one_past",[](auto &b,auto &f){auto *p=b.CreateGEP(b.getInt8Ty(),f.getArg(0),b.getInt64(32));b.CreateMemSet(p,b.getInt8(0),1,Align(1));},false);
 build("crosses_end",[](auto &b,auto &f){auto *p=b.CreateGEP(b.getInt8Ty(),f.getArg(0),b.getInt64(24));b.CreateMemSet(p,b.getInt8(0),16,Align(8));},false);
 build("lifetime_only",[](auto &b,auto &f){b.CreateLifetimeStart(f.getArg(0),b.getInt64(32));b.CreateLifetimeEnd(f.getArg(0),b.getInt64(32));},false);
 build("prefetch_only",[](auto &b,auto &f){b.CreateIntrinsic(Intrinsic::prefetch,{f.getArg(0)->getType()},{f.getArg(0),b.getInt32(0),b.getInt32(3),b.getInt32(1)});},false);
 auto branches=[](auto &b,auto &f,bool optional,bool both) {
  auto *yes=BasicBlock::Create(f.getContext(),"yes",&f);auto *no=BasicBlock::Create(f.getContext(),"no",&f);
  Value *condition=optional ? b.CreateIsNotNull(f.getArg(0)):f.getArg(2);b.CreateCondBr(condition,yes,no);
  b.SetInsertPoint(yes);b.CreateMemSet(f.getArg(0),b.getInt8(0),32,Align(8));b.CreateRetVoid();
  b.SetInsertPoint(no);if(both)b.CreateMemCpy(f.getArg(0),Align(8),f.getArg(1),Align(8),32);b.CreateRetVoid();
 };
 build("optional_fill",[&](auto &b,auto &f){branches(b,f,true,false);},false);
 build("conditional_fill",[&](auto &b,auto &f){branches(b,f,false,false);},false);
 build("alternative_accesses",[&](auto &b,auto &f){branches(b,f,false,true);},true);
 build("other_operand_only",[](auto &b,auto &f){b.CreateMemSet(f.getArg(1),b.getInt8(0),32,Align(8));},false);
 if(verifyModule(module,&errs()))return 2;
 std::string before;raw_string_ostream beforeStream(before);module.print(beforeStream,nullptr);beforeStream.flush();
 for(auto [argument,expected]:cases) {
  bool actual=ebpfos::requiresIncomingMemoryObject(*argument,32);
  if(actual!=expected){errs()<<argument->getParent()->getName()<<" expected="<<expected<<" actual="<<actual<<'\n';return 3;}
 }
 std::string after;raw_string_ostream afterStream(after);module.print(afterStream,nullptr);afterStream.flush();
 if(before!=after)return 4;
 outs()<<"{\"controls\":"<<cases.size()<<",\"source_ir_unchanged\":true,\"optimizer_facts_added\":0}\n";
}
