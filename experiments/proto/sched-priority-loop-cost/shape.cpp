// SPDX-License-Identifier: GPL-2.0-only
// Execute the first callback before entering a helper-driven loop.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <llvm/Transforms/InstCombine/InstCombine.h>
#include <llvm/Transforms/Scalar/SimplifyCFG.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
using namespace llvm;
static Function *callback(CallInst *call){
 if(call->arg_size()!=4||!call->use_empty())return nullptr;
 auto *address=dyn_cast<ConstantExpr>(call->getCalledOperand());if(!address||address->getOpcode()!=Instruction::IntToPtr)return nullptr;
 auto *id=dyn_cast<ConstantInt>(address->getOperand(0));if(!id||id->getZExtValue()!=181)return nullptr;
 auto *count=dyn_cast<ConstantInt>(call->getArgOperand(0));auto *flags=dyn_cast<ConstantInt>(call->getArgOperand(3));
 if(!count||count->getZExtValue()<2||count->getZExtValue()>8388608||!flags||!flags->isZero())return nullptr;
 auto *f=dyn_cast<Function>(call->getArgOperand(1));if(!f||f->isDeclaration()||f->arg_size()!=2||!f->getReturnType()->isIntegerTy(64)||!f->getArg(0)->getType()->isIntegerTy(32)||!f->getArg(1)->getType()->isPointerTy())return nullptr;
 for(auto *user:f->getArg(0)->users())if(!isa<DbgInfoIntrinsic>(user))return nullptr;
 return f;
}
static SmallVector<CallInst*,8> find(Module &m){SmallVector<CallInst*,8> result;for(auto &f:m)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i))if(callback(call))result.push_back(call);return result;}
static SmallVector<CallInst*,8> findReads(Module &m){
 SmallVector<CallInst*,8> result;
 for(auto &f:m)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i)){
  auto *callee=call->getCalledFunction();if(!callee||callee->isDeclaration()||!callee->hasFnAttribute("ebpfos.checked.read")||call->arg_size()!=5||call->isMustTailCall()||call->hasOperandBundles()||!call->getType()->isIntegerTy(64))continue;
  unsigned loads=0;bool valid=true;LoadInst *word=nullptr;
  for(auto &j:instructions(callee)){
   if(auto *load=dyn_cast<LoadInst>(&j)){word=load;loads++;if(load->getPointerOperand()!=callee->getArg(0)||!load->getType()->isIntegerTy(32)||!load->isVolatile()||load->isAtomic())valid=false;}
   else if(j.mayWriteToMemory()&&!isa<DbgInfoIntrinsic>(j)){auto *trap=dyn_cast<CallInst>(&j);if(!trap||!trap->isInlineAsm()||!trap->getMetadata("ebpfos.koperation.func")||!isa<UnreachableInst>(trap->getParent()->getTerminator()))valid=false;}
   if(auto *ret=dyn_cast<ReturnInst>(&j)){auto *extension=dyn_cast_or_null<ZExtInst>(ret->getReturnValue());if(!extension||extension->getOperand(0)!=word||!extension->getType()->isIntegerTy(64))valid=false;}
  }
  if(valid&&loads==1)result.push_back(call);
 }
 return result;
}
static SmallVector<CallInst*,4> findSteps(Module &m){
 SmallVector<CallInst*,4> result;SmallPtrSet<Function*,8> seen;
 for(auto *loop:find(m)){auto *cb=callback(loop);if(!seen.insert(cb).second)continue;
  for(auto &i:instructions(cb))if(auto *call=dyn_cast<CallInst>(&i)){
   auto *step=call->getCalledFunction();if(!step||step->isDeclaration()||step->arg_size()<2||!step->getReturnType()->isIntegerTy(64)||call->isMustTailCall()||call->hasOperandBundles()||call->getArgOperand(call->arg_size()-1)!=cb->getArg(1))continue;
   bool state=false;
   for(auto &j:instructions(step))if(auto *sw=dyn_cast<SwitchInst>(&j)){
    auto *load=dyn_cast<LoadInst>(sw->getCondition());if(!load||load->isVolatile()||load->isAtomic()||!load->getType()->isIntegerTy(64)||sw->getNumCases()!=3)continue;
    int64_t offset=0;if(GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,m.getDataLayout())!=step->getArg(step->arg_size()-1)||offset)continue;
    unsigned mask=0;for(auto &edge:sw->cases()){auto value=edge.getCaseValue()->getZExtValue();if(value<3)mask|=1U<<value;}if(mask==7)state=true;
   }
   if(state)result.push_back(call);
  }
 }
 return result;
}
static unsigned depth(Function *f,SmallPtrSet<Function*,8> &active){if(!active.insert(f).second)return 1000;unsigned result=0;for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i))if(auto *cb=callback(call))result=std::max(result,1+depth(cb,active));active.erase(f);return result;}
int main(int argc,char **argv){
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;StringRef mode=argv[2];if(mode!="base"&&mode!="clean"&&mode!="first"&&mode!="read"&&mode!="step")return 4;auto calls=find(*m);if(calls.empty())return 5;SmallPtrSet<Function*,8> changed;
 llvm::stable_sort(calls,[](CallInst *a,CallInst *b){SmallPtrSet<Function*,8> x,y;return depth(a->getFunction(),x)<depth(b->getFunction(),y);});
 for(auto *call:calls){auto *cb=callback(call);changed.insert(call->getFunction());outs()<<call->getFunction()->getName()<<','<<cb->getName()<<','<<cast<ConstantInt>(call->getArgOperand(0))->getZExtValue()<<'\n';
  if(mode!="first")continue;
  auto *pre=call->getParent();auto *slow=pre->splitBasicBlock(call,"loop.rest");auto *done=slow->splitBasicBlock(call->getNextNode(),"loop.done");auto *branch=pre->getTerminator();IRBuilder<> b(branch);auto location=call->getDebugLoc();if(!location&&pre->getParent()->getSubprogram())location=DILocation::get(c,pre->getParent()->getSubprogram()->getLine(),0,pre->getParent()->getSubprogram());b.SetCurrentDebugLocation(location);
  auto *visit=b.CreateCall(cb,{ConstantInt::get(cb->getArg(0)->getType(),0),call->getArgOperand(2)});visit->setCallingConv(cb->getCallingConv());auto *again=b.CreateICmpEQ(visit,ConstantInt::get(visit->getType(),0));b.CreateCondBr(again,slow,done);branch->eraseFromParent();
  auto *n=cast<ConstantInt>(call->getArgOperand(0));call->setArgOperand(0,ConstantInt::get(n->getType(),n->getZExtValue()-1));InlineFunctionInfo info;auto result=InlineFunction(*visit,info);if(!result.isSuccess()){errs()<<result.getFailureReason()<<'\n';return 6;}
 }
 if(mode=="step")for(auto *call:findSteps(*m)){changed.insert(call->getFunction());outs()<<call->getFunction()->getName()<<",returning_step,"<<call->getCalledFunction()->getName()<<'\n';InlineFunctionInfo info;auto result=InlineFunction(*call,info);if(!result.isSuccess())return 9;}
 if(mode=="read")for(auto *call:findReads(*m)){changed.insert(call->getFunction());outs()<<call->getFunction()->getName()<<",volatile_i32_read,"<<call->getCalledFunction()->getName()<<'\n';InlineFunctionInfo info;auto result=InlineFunction(*call,info);if(!result.isSuccess())return 8;}
 if(mode!="base"){
  PassBuilder pb;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;pb.registerLoopAnalyses(la);pb.registerFunctionAnalyses(fa);pb.registerCGSCCAnalyses(ca);pb.registerModuleAnalyses(ma);pb.crossRegisterProxies(la,fa,ca,ma);
  for(auto *f:changed){FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(SimplifyCFGPass());pm.run(*f,fa);}
 }
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
