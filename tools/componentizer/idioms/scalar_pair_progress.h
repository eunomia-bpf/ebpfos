// SPDX-License-Identifier: GPL-2.0-only
// Proved progress for unsigned pairs and pure contracted mask scans.
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/PatternMatch.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Transforms/Utils/LoopUtils.h"
namespace ebpfos {
struct ScalarPairProgress : llvm::PassInfoMixin<ScalarPairProgress> {
  using V=llvm::Value;
  struct Mask { llvm::Loop *loop; llvm::PHINode *word; V *initial,*mask; };
  static unsigned width(V *v) {return v->getType()->getIntegerBitWidth();}
  static V *unbox(V *v) {
    llvm::SmallPtrSet<V *,8> seen;
    while(auto *p=llvm::dyn_cast<llvm::PHINode>(v)) {
      if(!seen.insert(v).second)return nullptr;
      if(p->getNumIncomingValues()!=1)break;v=p->getIncomingValue(0);
    }
    return v;
  }
  static V *half(V *v) {
    auto *i=llvm::dyn_cast<llvm::BinaryOperator>(v);
    if(!i || i->getOpcode()!=llvm::Instruction::LShr)return nullptr;
    auto *n=llvm::dyn_cast<llvm::ConstantInt>(i->getOperand(1));
    return n && n->isOne()?i->getOperand(0):nullptr;
  }
  static V *odd(V *v) {
    auto *i=llvm::dyn_cast<llvm::BinaryOperator>(v);
    if(!i || i->getOpcode()!=llvm::Instruction::LShr)return nullptr;
    auto *n=llvm::dyn_cast<llvm::IntrinsicInst>(i->getOperand(1));
    return n && n->getIntrinsicID()==llvm::Intrinsic::cttz &&
      n->getArgOperand(0)==i->getOperand(0)?i->getOperand(0):nullptr;
  }
  static bool pure(llvm::Loop *l) {
    for(auto *b:l->blocks())for(auto &i:*b) {
      if(llvm::isa<llvm::DbgInfoIntrinsic>(i))continue;
      if(auto *c=llvm::dyn_cast<llvm::IntrinsicInst>(&i)) {
        switch(c->getIntrinsicID()) {
        case llvm::Intrinsic::umin:case llvm::Intrinsic::umax:
        case llvm::Intrinsic::cttz:continue;
        default:return false;
        }
      }
      if(i.mayReadOrWriteMemory() || llvm::isa<llvm::CallBase>(i))return false;
    }
    return true;
  }
  llvm::PreservedAnalyses run(llvm::Function &f,llvm::FunctionAnalysisManager &am) {
    using namespace llvm;
    auto &li=am.getResult<LoopAnalysis>(f);auto &dt=am.getResult<DominatorTreeAnalysis>(f);
    SmallVector<Mask,4> masks;
    for(auto *l:li.getLoopsInPreorder()) {
      auto *p=l->getLoopPredecessor(),*b=l->getLoopLatch();
      if(!p || !b || l->getNumBlocks()!=1 || !pure(l) || !hasMustProgress(l))continue;
      auto *br=dyn_cast<BranchInst>(b->getTerminator());
      if(!br || !br->isConditional() || br->getSuccessor(0)!=l->getHeader() || l->contains(br->getSuccessor(1)))continue;
      auto *eq=dyn_cast<ICmpInst>(br->getCondition());
      if(!eq || eq->getPredicate()!=ICmpInst::ICMP_EQ || !match(eq->getOperand(1),PatternMatch::m_Zero()))continue;
      auto *test=dyn_cast<BinaryOperator>(eq->getOperand(0));
      if(!test || test->getOpcode()!=Instruction::And)continue;
      auto *w=dyn_cast<PHINode>(test->getOperand(0));
      V *mask=test->getOperand(1);
      if(!w || w->getParent()!=l->getHeader() || w->getNumIncomingValues()!=2 || !l->isLoopInvariant(mask) ||
         !w->getType()->isIntegerTy() || (w->getType()->getIntegerBitWidth()!=32 && w->getType()->getIntegerBitWidth()!=64) ||
         half(w->getIncomingValueForBlock(b))!=w)continue;
      // With an invariant mask, w logical shifts produce zero forever.
      // This exact, effect-free source loop has mustprogress; consequently
      // every defined execution exits before that infinite suffix.
      unsigned phis=0;bool outputs=true;
      for(auto &i:*b) {
        phis+=isa<PHINode>(i);
        if(&i==w || isa<DbgInfoIntrinsic>(i) || i.isTerminator())continue;
        for(auto *u:i.users())if(auto *use=dyn_cast<Instruction>(u); !use ||
           (use->getParent()!=b && !isa<DbgInfoIntrinsic>(use)))outputs=false;
      }
      if(phis!=1 || !outputs || !mask->getType()->isIntegerTy(width(w)) || !f.getSubprogram() || !f.getSubprogram()->getUnit())continue;
      masks.push_back({l,w,w->getIncomingValueForBlock(p),mask});
    }
    for(auto m:masks) {
      auto *parent=f.getSubprogram();auto *module=f.getParent();auto *type=m.word->getType();
      auto *helper=Function::Create(FunctionType::get(type,{type,type},false),GlobalValue::ExternalLinkage,
        "__ebpfos_mask_normalize."+f.getName(),*module);
      helper->addFnAttr(Attribute::NoInline);helper->addFnAttr(Attribute::NoUnwind);
      helper->addFnAttr(Attribute::WillReturn);helper->setMemoryEffects(MemoryEffects::none());
      DIBuilder debug(*module,true);
      auto *integer=debug.createBasicType(width(m.word)==64?"unsigned long long":"unsigned int",width(m.word),dwarf::DW_ATE_unsigned);
      auto *prototype=debug.createSubroutineType(debug.getOrCreateTypeArray({integer,integer,integer}));
      auto *scope=debug.createFunction(parent->getUnit(),helper->getName(),helper->getName(),parent->getFile(),parent->getLine(),prototype,
        parent->getLine(),DINode::FlagArtificial | DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
      scope->replaceUnit(parent->getUnit());helper->setSubprogram(scope);debug.finalize();
      auto *entry=BasicBlock::Create(f.getContext(),"entry",helper);
      auto *loop=BasicBlock::Create(f.getContext(),"normalize",helper);
      auto *exit=BasicBlock::Create(f.getContext(),"exit",helper);
      IRBuilder<> ir(entry);ir.SetCurrentDebugLocation(DILocation::get(f.getContext(),parent->getLine(),0,scope));ir.CreateBr(loop);ir.SetInsertPoint(loop);
      auto *word=ir.CreatePHI(type,2);
      word->addIncoming(helper->getArg(0),entry);
      word->addIncoming(ir.CreateLShr(word,ConstantInt::get(type,1)),loop);
      ir.CreateCondBr(ir.CreateICmpEQ(ir.CreateAnd(word,helper->getArg(1)),ConstantInt::get(type,0)),loop,exit);
      ir.SetInsertPoint(exit);ir.CreateRet(word);
      auto *block=m.word->getParent();auto *branch=cast<BranchInst>(block->getTerminator());
      IRBuilder<> call(branch);call.SetCurrentDebugLocation(branch->getDebugLoc());
      auto *value=call.CreateCall(helper,{m.initial,m.mask});m.word->replaceAllUsesWith(value);
      auto *replacement=BranchInst::Create(branch->getSuccessor(1),branch);replacement->setDebugLoc(branch->getDebugLoc());branch->eraseFromParent();
      // Erase only the proved scan's dead pure arithmetic, including its PHI.
      bool removed=true;
      while(removed){removed=false;for(auto i=block->begin();i!=block->end();) {
        auto *instruction=&*i++;if(instruction!=value && !instruction->isTerminator() && !isa<DbgInfoIntrinsic>(instruction) && instruction->use_empty()) {
          instruction->eraseFromParent();removed=true;
        }
      }}
      errs()<<"mask_normalize "<<f.getName()<<" iterations<="<<width(helper->getArg(0))<<'\n';
    }
    return masks.empty()?PreservedAnalyses::all():PreservedAnalyses::none();
  }
};
}
