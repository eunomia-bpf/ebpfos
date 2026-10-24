// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "finite_memory_loop_iterators.h"
#include "llvm/Analysis/ValueTracking.h"
#include <functional>

namespace ebpfos {
// Recover affine and logical-shift recurrences from the numeric iterator ordinal.
// The iterator already represents the source bound; this changes no exits,
// iteration count, source memory effects or overflow behavior.
struct NumericIteratorInductions : llvm::PassInfoMixin<NumericIteratorInductions> {
  llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &analyses) {
    using namespace llvm;
    auto &functions=analyses.getResult<FunctionAnalysisManagerModuleProxy>(module).getManager();
    bool changed=false;
    for(Function &function:module) {
      if(function.isDeclaration())continue;
      // Source stack initialization can depend on visiting indices in order.
      // Keep that representation, and avoid extending crowded source frames.
      // The optimizer's own numeric iterator storage has no ordinary accesses.
      bool sourceStack=false;
      for(Instruction &instruction:instructions(function))if(auto *allocation=dyn_cast<AllocaInst>(&instruction)) {
        SmallVector<Value *,8> pending{allocation};SmallPtrSet<Value *,8> seen;
        while(!pending.empty()&&!sourceStack) {
          Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
          for(User *user:value->users()) {
            if(auto *gep=dyn_cast<GetElementPtrInst>(user);gep&&gep->hasAllZeroIndices()) {pending.push_back(gep);continue;}
            if(auto *cast=dyn_cast<BitCastInst>(user)) {pending.push_back(cast);continue;}
            if(auto *intrinsic=dyn_cast<IntrinsicInst>(user);intrinsic&&
                (isa<DbgInfoIntrinsic>(intrinsic)||intrinsic->getIntrinsicID()==Intrinsic::lifetime_start||
                 intrinsic->getIntrinsicID()==Intrinsic::lifetime_end))continue;
            auto *call=dyn_cast<CallInst>(user);auto *callee=call?call->getCalledFunction():nullptr;
            auto name=callee?nativeEssentialName(callee->getName()):StringRef();
            if(!callee||!callee->isDeclaration()||callee->getSection()!=".ksyms"||call->arg_empty()||
                call->getArgOperand(0)->stripPointerCasts()!=allocation||
                (name!="bpf_iter_num_new"&&name!="bpf_iter_num_next"&&name!="bpf_iter_num_destroy")) {
              sourceStack=true;break;
            }
          }
        }
        if(sourceStack)break;
      }
      if(sourceStack)continue;
      auto &loops=functions.getResult<LoopAnalysis>(function);
      auto &evolution=functions.getResult<ScalarEvolutionAnalysis>(function);
      auto &dominance=functions.getResult<DominatorTreeAnalysis>(function);
      struct Replacement {PHINode *phi;Value *start;ConstantInt *step;APInt minimum;APInt extent;bool logicalShift=false;};
      struct CarriedRange {PHINode *phi;APInt minimum;APInt extent;};
      struct Plan {BasicBlock *latch;CallInst *next;SmallVector<Replacement,4> values;SmallVector<CarriedRange,4> ranges;};
      SmallVector<Plan,4> plans;
      for(Loop *loop:loops.getLoopsInPreorder()) {
        auto *latch=loop->getLoopLatch(),*preheader=loop->getLoopPreheader();
        if(!latch||!preheader||!loop->getSubLoops().empty())continue;
        // Every source iteration must traverse an acyclic body. Natural-loop
        // nesting alone does not exclude irreducible cycles.
        SmallPtrSet<BasicBlock *,16> active,finished;
        std::function<bool(BasicBlock *)> acyclic=[&](BasicBlock *block) {
          if(finished.contains(block))return true;
          if(!active.insert(block).second)return false;
          for(BasicBlock *successor:successors(block))
            if(loop->contains(successor)&&successor!=loop->getHeader()&&!acyclic(successor))return false;
          active.erase(block);finished.insert(block);return true;
        };
        if(!acyclic(loop->getHeader()))continue;
        CallInst *next=nullptr;bool multiple=false;
        for(BasicBlock *block:loop->blocks())for(Instruction &instruction:*block)
          if(auto *call=dyn_cast<CallInst>(&instruction))if(auto *callee=call->getCalledFunction();
              callee&&callee->isDeclaration()&&callee->getSection()==".ksyms"&&
              nativeEssentialName(callee->getName())=="bpf_iter_num_next") {
            if(next)multiple=true;next=call;
          }
        if(!next||multiple||next->arg_size()!=1||!next->getType()->isPointerTy()||
            !dominance.dominates(next,latch->getTerminator())||
            !isKnownNonZero(next,module.getDataLayout(),0,nullptr,latch->getTerminator(),&dominance))continue;
        bool observedOnly=true;
        for(User *user:next->users()) {
          if(auto *load=dyn_cast<LoadInst>(user);load&&load->getPointerOperand()==next&&
              !load->isVolatile()&&!load->isAtomic())continue;
          if(auto *compare=dyn_cast<ICmpInst>(user);compare&&compare->isEquality()&&
              (isa<ConstantPointerNull>(compare->getOperand(0))||
               isa<ConstantPointerNull>(compare->getOperand(1))))continue;
          observedOnly=false;break;
        }
        if(!observedOnly)continue;
        Value *object=next->getArgOperand(0)->stripPointerCasts();
        auto *allocation=dyn_cast<AllocaInst>(object);
        if(!allocation)continue;
        // Exactly one initialization, outside this loop, and no escaping or
        // ordinary access to the opaque iterator storage.
        SmallVector<Value *,8> pending{allocation};SmallPtrSet<Value *,8> seen;
        CallInst *initialize=nullptr;bool valid=true;
        while(!pending.empty()&&valid) {
          Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
          for(User *user:value->users()) {
            if(auto *gep=dyn_cast<GetElementPtrInst>(user);gep&&gep->hasAllZeroIndices()) {pending.push_back(gep);continue;}
            if(auto *cast=dyn_cast<BitCastInst>(user)) {pending.push_back(cast);continue;}
            // Lifetime annotations observe no iterator bytes and do not
            // advance, initialize or expose the opaque numeric iterator.
            if(auto *intrinsic=dyn_cast<IntrinsicInst>(user);intrinsic&&
                (isa<DbgInfoIntrinsic>(intrinsic)||intrinsic->getIntrinsicID()==Intrinsic::lifetime_start||
                 intrinsic->getIntrinsicID()==Intrinsic::lifetime_end))continue;
            auto *call=dyn_cast<CallInst>(user);auto *callee=call?call->getCalledFunction():nullptr;
            if(!callee||call->arg_empty()||call->getArgOperand(0)->stripPointerCasts()!=object||
                !callee->isDeclaration()||callee->getSection()!=".ksyms") {valid=false;break;}
            auto name=nativeEssentialName(callee->getName());
            if(name=="bpf_iter_num_new") {
              if(initialize||call->arg_size()!=3) {valid=false;break;}initialize=call;
            } else if(name=="bpf_iter_num_next") {
              if(call!=next) {valid=false;break;}
            } else if(name=="bpf_iter_num_destroy") {
              if(loop->contains(call)||dominance.dominates(call,loop->getHeader())) {valid=false;break;}
            } else {valid=false;break;}
          }
        }
        auto *start=initialize?dyn_cast<ConstantInt>(initialize->getArgOperand(1)):nullptr;
        auto *end=initialize?dyn_cast<ConstantInt>(initialize->getArgOperand(2)):nullptr;
        if(!valid||!initialize||loop->contains(initialize)||!dominance.dominates(initialize,loop->getHeader())||
            !start||!start->isZero()||!end||end->getValue().isNegative()||end->isZero()||
            end->getValue().getLimitedValue()>(1u<<23))continue;
        Plan plan{latch,next,{},{}};
        for(PHINode &phi:loop->getHeader()->phis()) {
          if(phi.getNumIncomingValues()!=2||!phi.getType()->isIntegerTy())continue;
          Value *initial=phi.getIncomingValueForBlock(preheader);
          Value *update=phi.getIncomingValueForBlock(latch);
          if(auto *truncate=dyn_cast<TruncInst>(update)) {
            Value *wide=truncate->getOperand(0);
            if(auto *identity=dyn_cast<IntrinsicInst>(wide);identity&&
                identity->getIntrinsicID()==Intrinsic::bpf_passthrough)wide=identity->getArgOperand(1);
            if(auto *extend=dyn_cast<ZExtInst>(wide);extend&&extend->getSrcTy()==phi.getType())update=extend->getOperand(0);
          }
          if(auto *shift=dyn_cast<BinaryOperator>(update);shift&&
              shift->getOpcode()==Instruction::LShr&&shift->getOperand(0)==&phi&&
              loop->isLoopInvariant(initial)) {
            auto *amount=dyn_cast<ConstantInt>(shift->getOperand(1));
            auto range=evolution.getUnsignedRange(evolution.getSCEV(&phi));
            if(amount&&!amount->isZero()&&amount->getValue().ult(phi.getType()->getIntegerBitWidth())&&
                !range.isEmptySet()) {
              APInt minimum=range.getUnsignedMin(),extent=range.getUnsignedMax()-minimum+1;
              plan.values.push_back({&phi,initial,amount,minimum,extent,true});continue;
            }
          }
          auto *recurrence=dyn_cast<SCEVAddRecExpr>(evolution.getSCEV(&phi));
          if(!recurrence||recurrence->getLoop()!=loop||!recurrence->isAffine())continue;
          auto *step=dyn_cast<SCEVConstant>(recurrence->getStepRecurrence(evolution));
          if(!step||step->getAPInt().isZero()||!loop->isLoopInvariant(initial))continue;
          // Project only into the exact unsigned interval already proved for
          // the original PHI. This is an identity for every source value;
          // a coarser power-of-two mask can lose an array's memory bounds.
          auto range=evolution.getUnsignedRange(evolution.getSCEV(&phi));
          if(range.isEmptySet())continue;
          APInt minimum=range.getUnsignedMin(),maximum=range.getUnsignedMax();
          APInt extent=maximum-minimum+1;
          plan.values.push_back({&phi,initial,step->getValue(),minimum,extent});
        }
        if(plan.values.empty())continue;
        // Replacing a counter can also erase the verifier's correlation with
        // a bounded conditional sum. Prove its header interval from the source
        // backedge count and the maximum nonnegative increment per traversal.
        auto *maximum=dyn_cast<SCEVConstant>(evolution.getConstantMaxBackedgeTakenCount(loop));
        if(maximum&&maximum->getAPInt().getActiveBits()<=64) {
          for(PHINode &phi:loop->getHeader()->phis()) {
            if(!phi.getType()->isIntegerTy()||phi.getNumIncomingValues()!=2)continue;
            bool affine=false;for(auto &value:plan.values)affine|=value.phi==&phi;
            if(affine)continue;
            auto *initial=dyn_cast<ConstantInt>(phi.getIncomingValueForBlock(preheader));
            if(!initial)continue;
            SmallPtrSet<Value *,16> visited;
            std::function<std::optional<APInt>(Value *)> step=[&](Value *value)->std::optional<APInt> {
              if(value==&phi)return APInt(initial->getBitWidth(),0);
              if(!visited.insert(value).second)return std::nullopt;
              // Narrow PHIs keep a zero-extension through the BPF identity
              // intrinsic. Peel that exact round trip before proving a step.
              if(auto *truncate=dyn_cast<TruncInst>(value)) {
                Value *wide=truncate->getOperand(0);
                if(auto *identity=dyn_cast<IntrinsicInst>(wide);identity&&
                    identity->getIntrinsicID()==Intrinsic::bpf_passthrough)wide=identity->getArgOperand(1);
                if(auto *extend=dyn_cast<ZExtInst>(wide);extend&&extend->getSrcTy()==phi.getType())
                  return step(extend->getOperand(0));
              }
              if(auto *add=dyn_cast<BinaryOperator>(value);add&&add->getOpcode()==Instruction::Add) {
                Value *increment=nullptr;
                if(add->getOperand(0)==&phi)increment=add->getOperand(1);
                if(add->getOperand(1)==&phi)increment=add->getOperand(0);
                if(increment) {
                  auto range=evolution.getUnsignedRange(evolution.getSCEV(increment));
                  if(!range.isEmptySet())return range.getUnsignedMax();
                }
              }
              SmallVector<Value *,4> alternatives;
              if(auto *select=dyn_cast<SelectInst>(value))alternatives={select->getTrueValue(),select->getFalseValue()};
              else if(auto *merge=dyn_cast<PHINode>(value);merge&&loop->contains(merge))
                for(Value *incoming:merge->incoming_values())alternatives.push_back(incoming);
              if(alternatives.empty())return std::nullopt;
              APInt bound(initial->getBitWidth(),0);
              for(Value *alternative:alternatives) {
                auto candidate=step(alternative);if(!candidate)return std::nullopt;
                if(candidate->ugt(bound))bound=*candidate;
              }
              return bound;
            };
            auto increment=step(phi.getIncomingValueForBlock(latch));if(!increment)continue;
            unsigned wide=initial->getBitWidth()+65;
            APInt high=initial->getValue().zext(wide)+increment->zext(wide)*maximum->getAPInt().zextOrTrunc(wide);
            if(high.getActiveBits()>initial->getBitWidth())continue;
            APInt low=initial->getValue(),extent=high.trunc(low.getBitWidth())-low+1;
            if(!extent.isZero())plan.ranges.push_back({&phi,low,extent});
          }
        }
        plans.push_back(std::move(plan));
      }
      for(auto &plan:plans) {
        IRBuilder<> builder(plan.latch->getTerminator());builder.SetCurrentDebugLocation(plan.next->getDebugLoc());
        auto *index=builder.CreateLoad(builder.getInt32Ty(),plan.next,"source.iteration");
        for(auto &value:plan.values) {
          auto *type=value.phi->getType();
          Value *replacement=nullptr;
          if(value.logicalShift) {
            // Choose a single initial word even for LLVM undef/poison.
            // This refines those operands without changing any defined input.
            auto *preheader=value.phi->getIncomingBlock(1-value.phi->getBasicBlockIndex(plan.latch));
            IRBuilder<> entry(preheader->getTerminator());
            Value *initial=entry.CreateFreeze(value.start,"shift.initial");
            value.phi->setIncomingValueForBlock(preheader,initial);
            // Keep the ordinal wide: a narrow source word stays zero after
            // its width, even when another source word keeps the loop alive.
            Value *ordinal=builder.CreateZExt(index,builder.getInt64Ty());
            ordinal=builder.CreateAdd(ordinal,builder.getInt64(1));
            Value *distance=builder.CreateMul(ordinal,builder.getInt64(value.step->getZExtValue()));
            Value *within=builder.CreateICmpULT(distance,builder.getInt64(type->getIntegerBitWidth()));
            Value *safe=builder.CreateSelect(within,distance,builder.getInt64(0));
            Value *shifted=builder.CreateLShr(initial,builder.CreateZExtOrTrunc(safe,type));
            replacement=builder.CreateSelect(within,shifted,ConstantInt::get(type,0));
          } else {
            Value *ordinal=builder.CreateZExtOrTrunc(index,type);
            ordinal=builder.CreateAdd(ordinal,ConstantInt::get(type,1));
            Value *advance=builder.CreateMul(ordinal,value.step);
            replacement=builder.CreateAdd(value.start,advance);
          }
          if(!value.extent.isZero()) {
            auto *minimum=ConstantInt::get(module.getContext(),value.minimum);
            replacement=builder.CreateSub(replacement,minimum);
            replacement=builder.CreateURem(replacement,ConstantInt::get(module.getContext(),value.extent));
            replacement=builder.CreateAdd(replacement,minimum);
          }
          value.phi->setIncomingValueForBlock(plan.latch,replacement);
          errs()<<(value.logicalShift?"numeric_iterator_shift ":"numeric_iterator_induction ")
                <<function.getName()<<" width="<<type->getIntegerBitWidth()<<'\n';
          changed=true;
        }
        for(auto &range:plan.ranges) {
          Value *value=range.phi->getIncomingValueForBlock(plan.latch);
          auto *minimum=ConstantInt::get(module.getContext(),range.minimum);
          value=builder.CreateSub(value,minimum);
          value=builder.CreateURem(value,ConstantInt::get(module.getContext(),range.extent));
          value=builder.CreateAdd(value,minimum);
          range.phi->setIncomingValueForBlock(plan.latch,value);
          errs()<<"source_carried_range "<<function.getName()<<" width="<<range.phi->getType()->getIntegerBitWidth()<<'\n';
        }
      }
      if(!plans.empty())functions.invalidate(function,PreservedAnalyses::none());
    }
    return changed?PreservedAnalyses::none():PreservedAnalyses::all();
  }
};
} // namespace ebpfos
