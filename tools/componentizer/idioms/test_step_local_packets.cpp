// SPDX-License-Identifier: GPL-2.0-only
#include "returning_loop_steps.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <iostream>
using namespace llvm;
static const char *IR=R"IR(
target datalayout="e-p:64:64-i64:64-n32:64"
define internal i64 @read_packet(ptr nocapture readonly %p) {
 %q=getelementptr i64,ptr %p,i64 1
 %x=load i64,ptr %p,align 8
 %y=load i64,ptr %q,align 8
 %sum=add i64 %x,%y
 ret i64 %sum
}
define i64 @owner(i64 %n,ptr %record) {
entry:
 %packet=alloca [2 x i64],align 8
 br label %head
head:
 %i=phi i64 [0,%entry],[%next,%head]
 call void @llvm.lifetime.start.p0(i64 16,ptr %packet)
 %a=getelementptr [2 x i64],ptr %packet,i32 0,i32 0
 %b=getelementptr [2 x i64],ptr %packet,i32 0,i32 1
 store i64 %i,ptr %a,align 8
 store i64 %n,ptr %b,align 8
 %result=call i64 @read_packet(ptr %packet)
 call void @llvm.lifetime.end.p0(i64 16,ptr %packet)
 %next=add i64 %i,1
 %again=icmp ult i64 %next,%n
 br i1 %again,label %head,label %exit
exit:
 ret i64 %result
}
declare void @llvm.lifetime.start.p0(i64 immarg,ptr nocapture)
declare void @llvm.lifetime.end.p0(i64 immarg,ptr nocapture)
)IR";
int main() {
 for(unsigned test=0;test<15;++test) {
  LLVMContext context;SMDiagnostic error;auto m=parseAssemblyString(IR,error,context);
  if(!m){error.print("packet",errs());return 2;}
  auto &owner=*m->getFunction("owner");auto &callee=*m->getFunction("read_packet");
  auto *allocation=cast<AllocaInst>(&owner.getEntryBlock().front());
  IntrinsicInst *start=nullptr,*end=nullptr;CallInst *call=nullptr;
  StoreInst *write=nullptr;
  for(Instruction &i:instructions(owner)) {
   if(auto *intrinsic=dyn_cast<IntrinsicInst>(&i)) {
    if(intrinsic->getIntrinsicID()==Intrinsic::lifetime_start)start=intrinsic;
    if(intrinsic->getIntrinsicID()==Intrinsic::lifetime_end)end=intrinsic;
   } else if(auto *site=dyn_cast<CallInst>(&i))call=site;
   if(auto *store=dyn_cast<StoreInst>(&i))write=store;
  }
  switch(test) {
   case 1:start->eraseFromParent();break;
   case 2:end->eraseFromParent();break;
   case 3:write->eraseFromParent();break;
   case 4:write->moveAfter(call);break;
   case 5:end->moveBefore(owner.back().getTerminator());break;
   case 6:{IRBuilder<> b(callee.getEntryBlock().getTerminator());auto *bits=b.CreatePtrToInt(callee.getArg(0),b.getInt64Ty());cast<ReturnInst>(callee.getEntryBlock().getTerminator())->setOperand(0,bits);break;}
   case 7:{IRBuilder<> b(callee.getEntryBlock().getTerminator());b.CreateStore(b.getInt64(1),callee.getArg(0));break;}
   case 8:callee.deleteBody();break;
   case 9:{IRBuilder<> b(call);b.CreatePtrToInt(allocation,b.getInt64Ty());break;}
   case 10:write->setVolatile(true);break;
   case 11:cast<LoadInst>(&*std::next(callee.getEntryBlock().begin()))->setVolatile(true);break;
   case 12:call->addFnAttr(Attribute::Convergent);break;
   case 13:{
    auto *old=cast<GetElementPtrInst>(write->getPointerOperand());IRBuilder<> b(old);
    auto *wrong=b.CreateInBoundsGEP(ArrayType::get(b.getInt8Ty(),2),allocation,
        {b.getInt32(0),b.getInt32(1)});
    write->setOperand(1,wrong);old->eraseFromParent();break;
   }
   case 14:end->setArgOperand(0,ConstantInt::get(Type::getInt64Ty(context),8));break;
  }
  if(verifyModule(*m,&errs()))return 3;
  bool proved=ebpfos::returning_steps::stepLocalPacket(*allocation);
  if(proved!=(test==0)){std::cerr<<"bad proof case "<<test<<'\n';return 4;}
  std::cout<<"case="<<test<<" proved="<<proved;
  if(proved) {
   auto plan=ebpfos::returning_steps::cut(owner,*owner.getArg(1),2,0,1);
   if(!plan || plan.prefixLocals!=1 || verifyModule(*m,&errs()))return 5;
   DominatorTree tree(owner);
   if(!tree.dominates(allocation,call))return 6;
   std::cout<<" cuts="<<plan.cuts<<" scratch="<<plan.prefixLocals;
  }
  std::cout<<'\n';
 }
 return 0;
}
