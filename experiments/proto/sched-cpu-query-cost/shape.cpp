// SPDX-License-Identifier: GPL-2.0-only
// Inline a checked word read only from an existing one-word argument record.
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
static SmallVector<CallInst*,32> find(Module &m){
 SmallVector<CallInst*,32> result;
 for(auto &f:m){if(f.isDeclaration()||!f.hasFnAttribute("ebpfos.scalar-tail")||!f.getFnAttribute("ebpfos.scalar-tail").getValueAsString().ends_with(";0:i64;"))continue;
  auto *packet=f.getArg(f.arg_size()-1);if(!packet->getType()->isPointerTy()||packet->getType()->getPointerAddressSpace())continue;
  for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i)){
   auto *callee=call->getCalledFunction();if(!callee||callee->isDeclaration()||!callee->hasFnAttribute("ebpfos.checked.read")||call->isMustTailCall()||call->hasOperandBundles()||call->arg_size()!=5||!call->getType()->isIntegerTy(64))continue;
   int64_t offset=0;auto *root=GetPointerBaseWithConstantOffset(call->getArgOperand(0),offset,m.getDataLayout());if(root!=packet||offset)continue;
   unsigned loads=0;bool valid=true;LoadInst *word=nullptr;
   for(auto &j:instructions(callee)){
    if(auto *load=dyn_cast<LoadInst>(&j)){if(load->getPointerOperand()!=callee->getArg(0)||!load->getType()->isIntegerTy(64)||load->isAtomic()||load->isVolatile())valid=false;loads++;word=load;}
    else if(j.mayWriteToMemory()&&!isa<DbgInfoIntrinsic>(j)){
     auto *trap=dyn_cast<CallInst>(&j);if(!trap||!trap->isInlineAsm()||!trap->getMetadata("ebpfos.koperation.func")||!isa<UnreachableInst>(trap->getParent()->getTerminator()))valid=false;
    }
    if(auto *ret=dyn_cast<ReturnInst>(&j))if(ret->getReturnValue()!=word)valid=false;
   }
   if(valid&&loads==1)result.push_back(call);
  }
 }
 return result;
}
int main(int argc,char **argv){
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;StringRef mode=argv[2];if(mode!="base"&&mode!="clean"&&mode!="packet")return 4;auto calls=find(*m);if(calls.empty())return 5;SmallPtrSet<Function*,32> changed;
 for(auto *call:calls){changed.insert(call->getFunction());outs()<<call->getFunction()->getName()<<",bounded_argument_word,"<<call->getCalledFunction()->getName()<<'\n';}
 if(mode=="packet")for(auto *call:calls){InlineFunctionInfo info;auto r=InlineFunction(*call,info);if(!r.isSuccess()){errs()<<r.getFailureReason()<<'\n';return 6;}}
 if(mode!="base"){
  PassBuilder pb;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;pb.registerLoopAnalyses(la);pb.registerFunctionAnalyses(fa);pb.registerCGSCCAnalyses(ca);pb.registerModuleAnalyses(ma);pb.crossRegisterProxies(la,fa,ca,ma);
  for(auto *f:changed){FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(SimplifyCFGPass());pm.run(*f,fa);}
 }
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
