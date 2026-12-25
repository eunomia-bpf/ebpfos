// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/PatternMatch.h"
#include "llvm/IR/Dominators.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
inline bool addressZeroComparison(llvm::Use &use) {
  using namespace llvm;
  auto *cmp=dyn_cast<ICmpInst>(use.getUser());
  if(!cmp || !cmp->isEquality())return false;
  auto *other=dyn_cast<Constant>(cmp->getOperand(1-use.getOperandNo()));
  return other && other->isNullValue();
}

inline bool fullWidthAddress(llvm::PtrToIntInst *word) {
  const auto &layout=word->getModule()->getDataLayout();
  return !layout.isNonIntegralPointerType(word->getSrcTy()) &&
      word->getType()->isIntegerTy(layout.getPointerTypeSizeInBits(word->getSrcTy()));
}

// A full-width integral address observed only by zero tests preserves
// the pointer's null predicate. The test itself proves no dereference.
inline bool addressWordNullTest(llvm::User *user) {
  auto *word=llvm::dyn_cast<llvm::PtrToIntInst>(user);
  return word && !word->use_empty() && fullWidthAddress(word) &&
      llvm::all_of(word->uses(),addressZeroComparison);
}

// Reuse an index's ordinary integer extension in its source range check.
// Otherwise instruction selection can guard one masked 32-bit copy and index
// with a separately masked 64-bit copy, losing the checked register's range.
inline unsigned widenIndexPredicates(llvm::Function &function) {
  using namespace llvm;
  if(function.isDeclaration())return 0;
  DominatorTree dominators(function);
  SmallVector<ICmpInst *,8> selected;
  for(Instruction &instruction:instructions(function))
    if(auto *compare=dyn_cast<ICmpInst>(&instruction);compare && compare->isRelational())
      selected.push_back(compare);
  unsigned changed=0;
  for(ICmpInst *compare:selected) {
    bool guard=llvm::any_of(compare->users(),[](User *user) {
      if(auto *branch=dyn_cast<BranchInst>(user))return branch->isConditional();
      auto *binary=dyn_cast<BinaryOperator>(user);
      return binary && binary->getType()->isIntegerTy(1) && binary->hasOneUse() &&
          (binary->getOpcode()==Instruction::And || binary->getOpcode()==Instruction::Or) &&
          isa<BranchInst>(*binary->user_begin());
    });
    if(!guard)continue;
    unsigned side=isa<ConstantInt>(compare->getOperand(1)) ? 0 : 1;
    auto *bound=dyn_cast<ConstantInt>(compare->getOperand(1-side));
    Value *value=compare->getOperand(side);
    if(!bound || !value->getType()->isIntegerTy())continue;
    unsigned bits=value->getType()->getIntegerBitWidth(),width=bits;
    SmallVector<CastInst *,8> extensions;
    for(User *user:value->users()) {
      auto *extend=dyn_cast<CastInst>(user);
      if(!extend || !(compare->isSigned() ? isa<SExtInst>(extend) : isa<ZExtInst>(extend)) ||
          !extend->getType()->isIntegerTy())continue;
      unsigned candidate=extend->getType()->getIntegerBitWidth();
      bool index=llvm::any_of(extend->uses(),[](Use &use) {
        auto *gep=dyn_cast<GetElementPtrInst>(use.getUser());
        return gep && &use!=&gep->getOperandUse(0);
      });
      if(candidate<=bits || candidate>64 || !index ||
          !dominators.dominates(compare,extend))continue;
      width=std::max(width,candidate);extensions.push_back(extend);
    }
    if(width==bits)continue;
    IRBuilder<> builder(compare);builder.SetCurrentDebugLocation(compare->getDebugLoc());
    auto *type=IntegerType::get(function.getContext(),width);
    // Make a fresh, unflagged extension: moving an original nneg promise
    // ahead of the source guard would introduce poison on its rejected arm.
    Value *extended=compare->isSigned() ? builder.CreateSExt(value,type,"scalar.index") :
        builder.CreateZExt(value,type,"scalar.index");
    // A compiler-owned scalar cell preserves this one wide value through
    // instruction selection, which otherwise narrows the comparison again.
    // No source expression can name the cell; the source checks, accesses and
    // integer value stay unchanged. Stock verification checks its stack uses.
    IRBuilder<> entry(&*function.getEntryBlock().getFirstInsertionPt());
    auto *cell=entry.CreateAlloca(type,nullptr,"scalar.index.cell");cell->setAlignment(Align(8));
    auto *bytes=builder.getInt64(width/8);
    builder.CreateLifetimeStart(cell,bytes);
    builder.CreateAlignedStore(extended,cell,Align(8));
    auto *wide=builder.CreateAlignedLoad(type,cell,Align(8),"scalar.index.value");
    wide->setVolatile(true);
    builder.CreateLifetimeEnd(cell,bytes);
    compare->setOperand(side,wide);
    compare->setOperand(1-side,ConstantInt::get(type,compare->isSigned() ?
        bound->getValue().sext(width) : bound->getValue().zext(width)));
    for(CastInst *extend:extensions)if(extend->getType()==type) {
      extend->replaceAllUsesWith(wide);extend->eraseFromParent();
    }
    ++changed;errs()<<"SCALAR_INDEX_PREDICATE "<<function.getName()<<'\n';
  }
  return changed;
}
// Preserve both outgoing PHI edges. The short-circuit destination is
// reachable from either test, the other destination only from the second.
inline void splitPredicateBranch(llvm::BranchInst *branch,llvm::Value *left,
                                 llvm::Value *right,bool disjunction) {
  using namespace llvm;
  auto *head=branch->getParent(),*yes=branch->getSuccessor(0),*no=branch->getSuccessor(1);
  auto *rhs=BasicBlock::Create(branch->getContext(),"scalar.predicate.rhs",head->getParent(),head->getNextNode());
  IRBuilder<> next(rhs);next.SetCurrentDebugLocation(branch->getDebugLoc());
  next.CreateCondBr(right,yes,no);
  for(BasicBlock *target:{yes,no})for(PHINode &phi:target->phis()) {
    int index=phi.getBasicBlockIndex(head);
    if(index<0)continue;
    if(target==(disjunction ? yes : no))phi.addIncoming(phi.getIncomingValue(index),rhs);
    else phi.setIncomingBlock(index,rhs);
  }
  IRBuilder<> first(branch);first.SetCurrentDebugLocation(branch->getDebugLoc());
  first.CreateCondBr(left,disjunction ? yes : rhs,disjunction ? rhs : no);
  branch->eraseFromParent();
}

inline void splitPointerPredicate(llvm::Instruction &result, llvm::Value *left,
                                  llvm::Value *right, bool disjunction) {
  using namespace llvm;
  auto *head=result.getParent();
  auto *tail=head->splitBasicBlock(&result,"pointer.predicate.join");
  auto *rhs=BasicBlock::Create(result.getContext(),"pointer.predicate.rhs",head->getParent(),tail);
  IRBuilder<> next(rhs);next.SetCurrentDebugLocation(result.getDebugLoc());
  next.CreateBr(tail);
  head->getTerminator()->eraseFromParent();
  IRBuilder<> branch(head);branch.SetCurrentDebugLocation(result.getDebugLoc());
  // A new branch must not make an unobserved poison condition immediate UB.
  // Freeze only the Boolean; this creates no pointer or memory facts.
  auto *condition=branch.CreateFreeze(left);
  branch.CreateCondBr(condition,disjunction ? tail : rhs,disjunction ? rhs : tail);
  auto *value=PHINode::Create(branch.getInt1Ty(),2,"pointer.predicate",&result);
  value->setDebugLoc(result.getDebugLoc());
  value->addIncoming(branch.getInt1(disjunction),head);
  value->addIncoming(right,rhs);
  IRBuilder<> builder(&result);
  result.replaceAllUsesWith(builder.CreateZExtOrTrunc(value,result.getType()));
  result.eraseFromParent();
}

// Keep the null test on its own edge. In particular, (p && flag) and
// (!p || flag) can otherwise branch on a scalar with no link back to p.
inline bool splitPointerCondition(llvm::Instruction &condition) {
  using namespace llvm;
  using namespace PatternMatch;
  Value *left, *right;
  bool either=match(&condition,m_LogicalOr(m_Value(left),m_Value(right)));
  if (!either && !match(&condition,m_LogicalAnd(m_Value(left),m_Value(right)))) return false;
  auto zeroTest=[](Value *v, bool nonzero) {
    auto *cmp=dyn_cast<ICmpInst>(v);
    return cmp && cmp->getPredicate()==(nonzero ? ICmpInst::ICMP_NE : ICmpInst::ICMP_EQ) &&
        isa<ConstantPointerNull>(cmp->getOperand(1));
  };
  bool paired=isa<SelectInst>(condition) && zeroTest(left,either) && zeroTest(right,either);
  auto *branch=condition.hasOneUse() ? dyn_cast<BranchInst>(*condition.user_begin()) : nullptr;
  if (branch && branch->getSuccessor(0)!=branch->getSuccessor(1)) {
    // A pointer observed only for truth needs no refinement downstream.
    auto guardsPointer=[&](Value *v) {
      return zeroTest(v,!either) && !cast<ICmpInst>(v)->getOperand(0)->hasOneUse();
    };
    if (!paired && !guardsPointer(left) && !guardsPointer(right)) return false;
    // Preserve operand order so a select's masked RHS is never required
    // on the short-circuit edge.
    splitPredicateBranch(branch,left,right,either);
    condition.eraseFromParent();
  } else if (paired) splitPointerPredicate(condition,left,right,either);
  else return false;
  return true;
}

// Run after optimization, which can rebuild selects from separate branches.
inline unsigned lowerPointerSelects(llvm::Module &module) {
  using namespace llvm;
  if (!Triple(module.getTargetTriple()).isBPF()) return 0;
  SmallVector<Instruction *,16> choices;
  for (auto &function : module)
    for (auto &inst : instructions(function))
      if (inst.getType()->isIntegerTy(1) && !inst.use_empty() &&
          (isa<SelectInst>(inst) || inst.getOpcode()==Instruction::And || inst.getOpcode()==Instruction::Or))
        choices.push_back(&inst);
  unsigned count=0;
  for (auto *choice : choices) count+=splitPointerCondition(*choice);
  return count;
}

// SelectionDAG can fold (p != NULL) | (q != NULL), or the corresponding
// conjunction of zero tests, into an OR of the address registers. BPF retains
// their pointer types: that operation is prohibited even when only its truth
// value is used. Keep the original predicates in separate control-flow blocks.
// No address bits, memory access, parameter contract or source effect changes.
inline unsigned lowerPointerPredicates(llvm::Module &module) {
  using namespace llvm;
  if (!Triple(module.getTargetTriple()).isBPF())return 0;
  auto pointerZero=[](Value *value) -> ICmpInst * {
    if (auto *extend=dyn_cast<ZExtInst>(value)) {
      if (!extend->getSrcTy()->isIntegerTy(1))return nullptr;
      value=extend->getOperand(0);
    }
    auto *compare=dyn_cast<ICmpInst>(value);
    if (!compare || !compare->isEquality())return nullptr;
    for (Value *operand:compare->operands()) {
      if (isa<ConstantPointerNull>(operand))return compare;
      // The address may still be a full-width integer here. Require every
      // use of that conversion, including this comparison, to test zero.
      if (auto *word=dyn_cast<PtrToIntInst>(operand);word && addressWordNullTest(word))
        return compare;
    }
    return nullptr;
  };
  unsigned count=0;
  for (Function &function:module) {
    count+=widenIndexPredicates(function);
    // Keep source range checks as distinct branches. Combining their Boolean
    // results loses the separate scalar bounds at an indexed access. Both
    // comparisons and all preceding effects remain evaluated as before.
    SmallVector<BranchInst *,8> ranges;
    auto range=[](Value *value) -> ICmpInst * {
      auto *compare=dyn_cast<ICmpInst>(value);
      if(!compare || !compare->getOperand(0)->getType()->isIntegerTy())return nullptr;
      unsigned bits=compare->getOperand(0)->getType()->getIntegerBitWidth();
      if(bits!=8 && bits!=16 && bits!=32 && bits!=64)return nullptr;
      return isa<ConstantInt>(compare->getOperand(0)) ||
          isa<ConstantInt>(compare->getOperand(1)) ? compare : nullptr;
    };
    for(Instruction &instruction:instructions(function)) {
      auto *branch=dyn_cast<BranchInst>(&instruction);
      if(!branch || !branch->isConditional() ||
          branch->getSuccessor(0)==branch->getSuccessor(1))continue;
      auto *binary=dyn_cast<BinaryOperator>(branch->getCondition());
      if(!binary || !binary->hasOneUse() || !binary->getType()->isIntegerTy(1) ||
          (binary->getOpcode()!=Instruction::Or && binary->getOpcode()!=Instruction::And))continue;
      auto *left=range(binary->getOperand(0)),*right=range(binary->getOperand(1));
      if(left && right && (left->isRelational() || right->isRelational()))ranges.push_back(branch);
    }
    for(BranchInst *branch:ranges) {
      auto *binary=cast<BinaryOperator>(branch->getCondition());
      splitPredicateBranch(branch,binary->getOperand(0),binary->getOperand(1),
                           binary->getOpcode()==Instruction::Or);
      binary->eraseFromParent();++count;
      errs()<<"SCALAR_PREDICATE_CFG "<<function.getName()<<'\n';
    }
    // The input may already combine the two addresses. Recover the Boolean
    // pair only when the OR feeds a single zero test and no bits escape.
    SmallVector<BinaryOperator *,8> combined;
    for (Instruction &instruction:instructions(function)) {
      auto *bits=dyn_cast<PossiblyDisjointInst>(&instruction);
      if (!bits || bits->isDisjoint() || !bits->hasOneUse() ||
          !addressZeroComparison(*bits->use_begin()) || (*bits->user_begin())->use_empty())continue;
      if (all_of(bits->operands(),[](Value *operand) {
            auto *word=dyn_cast<PtrToIntInst>(operand);
            return word && word->hasOneUse() && fullWidthAddress(word);
          }))combined.push_back(bits);
    }
    for (BinaryOperator *bits:combined) {
      auto *test=cast<ICmpInst>(*bits->user_begin());
      IRBuilder<> builder(test);
      auto *zero=ConstantInt::get(bits->getType(),0);
      auto *left=builder.CreateICmp(test->getPredicate(),bits->getOperand(0),zero);
      auto *right=builder.CreateICmp(test->getPredicate(),bits->getOperand(1),zero);
      test->replaceAllUsesWith(test->getPredicate()==ICmpInst::ICMP_EQ ?
          builder.CreateAnd(left,right) : builder.CreateOr(left,right));
      test->eraseFromParent();
      bits->eraseFromParent();
    }
    SmallVector<BinaryOperator *,8> selected;
    for (Instruction &instruction:instructions(function)) {
      auto *binary=dyn_cast<BinaryOperator>(&instruction);
      if (binary && !binary->use_empty() &&
          (binary->getOpcode()==Instruction::Or || binary->getOpcode()==Instruction::And) &&
          pointerZero(binary->getOperand(0)) && pointerZero(binary->getOperand(1)))
        selected.push_back(binary);
    }
    for (BinaryOperator *binary:selected) {
      splitPointerPredicate(*binary,pointerZero(binary->getOperand(0)),
                            pointerZero(binary->getOperand(1)),binary->getOpcode()==Instruction::Or);
      ++count;
      errs()<<"POINTER_PREDICATE_CFG "<<function.getName()<<'\n';
    }
  }
  return count;
}
} // namespace ebpfos
