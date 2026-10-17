// SPDX-License-Identifier: GPL-2.0-only
// Exact grouping of callbacks: preserve each source step and early exit.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <llvm/Transforms/InstCombine/InstCombine.h>
#include <llvm/Transforms/Scalar/SimplifyCFG.h>
#include <llvm/Transforms/Scalar/EarlyCSE.h>
#include <llvm/Transforms/Scalar/GVN.h>
#include <llvm/Transforms/Scalar/DeadStoreElimination.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
using namespace llvm;
static bool helper(CallInst *call){
 auto *ce=dyn_cast<ConstantExpr>(call->getCalledOperand());
 if(!ce||ce->getOpcode()!=Instruction::IntToPtr)return false;
 auto *n=dyn_cast<ConstantInt>(ce->getOperand(0));return n&&n->equalsInt(181);
}
static Function *leaf(CallInst *call,unsigned group){
 if(!helper(call)||call->arg_size()!=4||!call->use_empty())return nullptr;
 auto *n=dyn_cast<ConstantInt>(call->getArgOperand(0));auto *flags=dyn_cast<ConstantInt>(call->getArgOperand(3));
 if(!n||!n->getZExtValue()||n->getZExtValue()>8388608||n->getZExtValue()%group||!flags||!flags->isZero())return nullptr;
 auto *f=dyn_cast<Function>(call->getArgOperand(1));
 if(!f||!f->hasOneUse()||f->isDeclaration()||f->arg_size()!=2||!f->getReturnType()->isIntegerTy(64)||!f->getArg(0)->getType()->isIntegerTy(32)||!f->getArg(1)->getType()->isPointerTy())return nullptr;
 for(auto *u:f->getArg(0)->users())if(!isa<DbgInfoIntrinsic>(u))return nullptr;
 for(auto &i:instructions(f))if(auto *c=dyn_cast<CallInst>(&i))if(helper(c))return nullptr;
 return f;
}
int main(int argc,char **argv){
 if(argc!=4)return 2;unsigned group=0;if(StringRef(argv[2]).getAsInteger(10,group)||(group!=1&&group!=2&&group!=4&&group!=8))return 3;
 LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 4;
 SmallVector<CallInst*,4> calls;for(auto &f:*m)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i))if(leaf(call,group))calls.push_back(call);
 if(calls.empty())return 5;
 SmallPtrSet<Function*,4> changed;
 for(auto *call:calls){auto *cb=leaf(call,group);outs()<<call->getFunction()->getName()<<','<<cb->getName()<<','<<group<<','<<cast<ConstantInt>(call->getArgOperand(0))->getZExtValue()<<'\n';
  changed.insert(cb);if(group==1)continue;
  // The fixture has one use per callback. Refuse shared callbacks because
  // changing their body would also change other drivers' iteration counts.
  if(!cb->hasOneUse())return 6;
  ValueToValueMapTy map;auto *single=CloneFunction(cb,map);single->setName(cb->getName()+".single");single->setLinkage(GlobalValue::InternalLinkage);
  auto linkage=cb->getLinkage();SmallVector<std::pair<unsigned,MDNode*>,4> metadata;cb->getAllMetadata(metadata);cb->deleteBody();cb->setLinkage(linkage);for(auto [kind,node]:metadata)cb->setMetadata(kind,node);auto *entry=BasicBlock::Create(c,"entry",cb);IRBuilder<> b(entry);SmallVector<CallInst*,8> visits;
  if(auto *sp=cb->getSubprogram())b.SetCurrentDebugLocation(DILocation::get(c,sp->getLine(),0,sp));
  for(unsigned i=0;i<group;i++){
   auto *visit=b.CreateCall(single,{ConstantInt::get(cb->getArg(0)->getType(),0),cb->getArg(1)});visit->setCallingConv(single->getCallingConv());visits.push_back(visit);
   if(i+1==group){b.CreateRet(visit);break;}
   auto *stop=BasicBlock::Create(c,"stop",cb),*next=BasicBlock::Create(c,"next",cb);b.CreateCondBr(b.CreateICmpNE(visit,ConstantInt::get(visit->getType(),0)),stop,next);b.SetInsertPoint(stop);b.CreateRet(visit);b.SetInsertPoint(next);
  }
  for(auto *visit:visits){InlineFunctionInfo info;auto result=InlineFunction(*visit,info);if(!result.isSuccess()){errs()<<result.getFailureReason()<<'\n';return 7;}}
  single->eraseFromParent();auto *n=cast<ConstantInt>(call->getArgOperand(0));call->setArgOperand(0,ConstantInt::get(n->getType(),n->getZExtValue()/group));
 }
 PassBuilder pb;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;pb.registerLoopAnalyses(la);pb.registerFunctionAnalyses(fa);pb.registerCGSCCAnalyses(ca);pb.registerModuleAnalyses(ma);pb.crossRegisterProxies(la,fa,ca,ma);
 for(auto *f:changed){FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(SimplifyCFGPass());pm.addPass(EarlyCSEPass());pm.addPass(GVNPass());pm.addPass(DSEPass());pm.addPass(InstCombinePass());pm.addPass(SimplifyCFGPass());pm.run(*f,fa);}
 if(verifyModule(*m,&errs()))return 8;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 9;WriteBitcodeToFile(*m,out);return 0;
}
