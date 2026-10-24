// SPDX-License-Identifier: GPL-2.0-only
#include "iterator_induction.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Support/SourceMgr.h"
#include <iostream>
using namespace llvm;
int main() {
 const char *ir=R"IR(
target datalayout="e-p:64:64-i64:64-n32:64"
define i64 @walk(ptr %p) {
entry: br label %loop
loop:
 %i=phi i64 [0,%entry],[%inc,%loop]
 %sum=phi i64 [0,%entry],[%total,%loop]
 %cell=getelementptr i8,ptr %p,i64 %i
 %byte=load volatile i8,ptr %cell
 %value=zext i8 %byte to i64
 %total=add i64 %sum,%value
 %inc=add nuw i64 %i,1
 %more=icmp ult i64 %inc,16
 br i1 %more,label %loop,label %exit
exit: ret i64 %total
}
)IR";
 for(unsigned variant=0;variant<5;++variant) {
  LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(ir,error,context);
  if(!module)return 1;
  LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;PassBuilder pb;
  pb.registerModuleAnalyses(ma);pb.registerCGSCCAnalyses(ca);pb.registerFunctionAnalyses(fa);pb.registerLoopAnalyses(la);pb.crossRegisterProxies(la,fa,ca,ma);
  ModulePassManager lower;lower.addPass(ebpfos::SourceLoopIterators());lower.run(*module,ma);
  CallInst *initialize=nullptr;AllocaInst *storage=nullptr;SmallVector<Instruction *,4> annotations;
  for(Instruction &i:instructions(*module->getFunction("walk"))) {
   if(auto *a=dyn_cast<AllocaInst>(&i))storage=a;
   if(auto *call=dyn_cast<CallInst>(&i);call&&call->getCalledFunction()&&call->getCalledFunction()->getName()=="bpf_iter_num_new")initialize=call;
   if(auto *intrinsic=dyn_cast<IntrinsicInst>(&i);intrinsic&&(intrinsic->getIntrinsicID()==Intrinsic::lifetime_start||intrinsic->getIntrinsicID()==Intrinsic::lifetime_end))annotations.push_back(intrinsic);
  }
  if(!initialize||!storage||annotations.size()<2)return 2;
  if(variant==1)for(auto *i:annotations)i->eraseFromParent();
  IRBuilder<> edit(initialize->getNextNode());
  if(variant==2)edit.CreateLoad(edit.getInt64Ty(),storage)->setVolatile(true);
  if(variant==3)initialize->setArgOperand(1,edit.getInt32(1));
  if(variant==4)edit.CreateCall(module->getFunction("bpf_iter_num_next"),{initialize->getArgOperand(0)});
  fa.invalidate(*module->getFunction("walk"),PreservedAnalyses::none());
  ModulePassManager recover;recover.addPass(ebpfos::NumericIteratorInductions());recover.run(*module,ma);
  if(verifyModule(*module,&errs()))return 3;
  bool represented=false;for(Instruction&i:instructions(*module->getFunction("walk")))represented|=i.getName().starts_with("source.iteration");
  if(represented!=(variant<2))return 4;
  std::cout<<"case="<<variant<<" represented="<<represented<<'\n';
 }
 std::cout<<"COMPLETED,5,errors,0\n";
}
