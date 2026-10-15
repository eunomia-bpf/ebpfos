// SPDX-License-Identifier: GPL-2.0-only
// Share a pure scalar expression before considering its calling boundary.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Dominators.h>
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/Support/KnownBits.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <llvm/Transforms/InstCombine/InstCombine.h>
#include <llvm/Transforms/Scalar/SimplifyCFG.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
using namespace llvm;
static bool pure(Function *f){
 if(!f||f->isDeclaration()||!f->doesNotAccessMemory()||!f->doesNotThrow()||!f->hasFnAttribute(Attribute::WillReturn)||f->size()!=1)return false;
 for(auto &i:instructions(f))if(!isa<DbgInfoIntrinsic>(i)&&!isa<ReturnInst>(i)&&!isa<BinaryOperator>(i)&&!isa<CastInst>(i)&&!isa<SelectInst>(i)&&!isa<ICmpInst>(i))return false;
 return true;
}
static bool equivalent(Value *a,Value *b,unsigned depth=0){
 if(a==b)return true;if(depth>64||a->getType()!=b->getType())return false;
 if(auto *x=dyn_cast<Argument>(a)){auto *y=dyn_cast<Argument>(b);return y&&x->getArgNo()==y->getArgNo();}
 auto *x=dyn_cast<Instruction>(a),*y=dyn_cast<Instruction>(b);
 if(!x||!y||!x->isSameOperationAs(y)||x->getRawSubclassOptionalData()!=y->getRawSubclassOptionalData())return false;
 for(unsigned n=0;n<x->getNumOperands();n++)if(!equivalent(x->getOperand(n),y->getOperand(n),depth+1))return false;
 return true;
}
struct Pair {CallInst *index,*next;};
static SmallVector<Pair,8> find(Module &m){
 SmallVector<Pair,8> result;
 for(auto &f:m){if(f.isDeclaration())continue;DominatorTree dt(f);SmallVector<CallInst*,8> calls;
  for(auto &i:instructions(f))if(auto *c=dyn_cast<CallInst>(&i))if(pure(c->getCalledFunction())&&!c->isMustTailCall()&&!c->hasOperandBundles())calls.push_back(c);
  for(auto *a:calls){auto *ret=cast<ReturnInst>(a->getCalledFunction()->front().getTerminator());auto *tr=dyn_cast_or_null<TruncInst>(ret->getReturnValue());
   if(!tr||!tr->getType()->isIntegerTy(32)||!tr->getOperand(0)->getType()->isIntegerTy(64))continue;
   auto known=computeKnownBits(tr->getOperand(0),m.getDataLayout());if(known.countMaxActiveBits()>32)continue;
   for(auto *b:calls){if(a==b||!dt.dominates(a,b)||a->arg_size()!=b->arg_size())continue;bool same=true;for(unsigned n=0;n<a->arg_size();n++)same&=a->getArgOperand(n)==b->getArgOperand(n);if(!same)continue;
    auto *end=cast<ReturnInst>(b->getCalledFunction()->front().getTerminator());auto *add=dyn_cast_or_null<BinaryOperator>(end->getReturnValue());if(!add||add->getOpcode()!=Instruction::Add||!add->getType()->isIntegerTy(64))continue;
    auto *one=dyn_cast<ConstantInt>(add->getOperand(1));if(!one||!one->isOne()||!equivalent(tr->getOperand(0),add->getOperand(0)))continue;
    result.push_back({a,b});
   }
  }
 }return result;
}
int main(int argc,char **argv){
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 3;StringRef mode=argv[2];if(mode!="clean"&&mode!="fused"&&mode!="inline")return 4;
 auto pairs=find(*m);if(pairs.size()!=3){errs()<<"pairs="<<pairs.size()<<'\n';return 5;}
 SmallPtrSet<Function*,8> changed;outs()<<"function,index_helper,next_helper\n";
 for(auto p:pairs){outs()<<p.index->getFunction()->getName()<<','<<p.index->getCalledFunction()->getName()<<','<<p.next->getCalledFunction()->getName()<<'\n';changed.insert(p.index->getFunction());
  if(mode!="clean"){IRBuilder<> b(p.next);auto *value=b.CreateAdd(b.CreateZExt(p.index,b.getInt64Ty()),b.getInt64(1));p.next->replaceAllUsesWith(value);p.next->eraseFromParent();}
 }
 if(mode=="inline")for(auto p:pairs){InlineFunctionInfo info;auto r=InlineFunction(*p.index,info);if(!r.isSuccess())return 6;}
 PassBuilder pb;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;pb.registerLoopAnalyses(la);pb.registerFunctionAnalyses(fa);pb.registerCGSCCAnalyses(ca);pb.registerModuleAnalyses(ma);pb.crossRegisterProxies(la,fa,ca,ma);
 for(auto *f:changed){FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(SimplifyCFGPass());pm.run(*f,fa);}
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
