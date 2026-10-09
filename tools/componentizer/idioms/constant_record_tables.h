// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Transforms/Utils/ScalarEvolutionExpander.h"
#include "llvm/Transforms/Utils/Local.h"

namespace ebpfos {
// Expose immutable record fields to scalar bounds analysis. A header read of
// the same allocation dominates every backedge and advances one record per
// iteration. Thus a defined source execution cannot skip the end of that
// allocation and wrap around to a different field. The scalar IV expresses
// precisely that source recurrence; it is not a clamp or a new trip limit.
// Mutable/interposable data, volatile/atomic reads, pointer fields, arbitrary
// cursors and loops without this mandatory read keep their original loads.
inline unsigned lowerConstantRecordTables(llvm::Function &function,
                                          llvm::FunctionAnalysisManager &analyses) {
  using namespace llvm;
  auto &se=analyses.getResult<ScalarEvolutionAnalysis>(function);
  auto &dt=analyses.getResult<DominatorTreeAnalysis>(function);
  const auto &layout=function.getParent()->getDataLayout();
  struct Plan {LoadInst *load;const SCEV *index;SmallVector<ConstantInt *,64> values;Value *expanded=nullptr;};
  SmallVector<Plan,8> plans;
  auto recurrence=[&](LoadInst &load,GlobalVariable *global)->const SCEVAddRecExpr * {
    if(load.isVolatile() || load.isAtomic() || load.getPointerAddressSpace())return nullptr;
    auto *expression=se.getSCEV(load.getPointerOperand());
    auto *base=dyn_cast<SCEVUnknown>(se.getPointerBase(expression));
    if(!base || base->getValue()!=global)return nullptr;
    return dyn_cast<SCEVAddRecExpr>(se.getMinusSCEV(expression,base));
  };
  for(Instruction &instruction:instructions(function)) {
    auto *load=dyn_cast<LoadInst>(&instruction);
    if(!load || !load->getType()->isIntegerTy() || load->getType()->getIntegerBitWidth()>64 ||
        load->isAtomic() || load->isVolatile() || load->getPointerAddressSpace())continue;
    auto *expression=se.getSCEV(load->getPointerOperand());
    auto *base=dyn_cast<SCEVUnknown>(se.getPointerBase(expression));
    auto *global=base ? dyn_cast<GlobalVariable>(base->getValue()) : nullptr;
    auto *array=global ? dyn_cast<ArrayType>(global->getValueType()) : nullptr;
    auto *record=array ? dyn_cast<StructType>(array->getElementType()) : nullptr;
    if(!record || record->isOpaque() || !global->isConstant() ||
        !global->hasDefinitiveInitializer() || global->isThreadLocal() || global->getAddressSpace() ||
        !array->getNumElements() || array->getNumElements()>64)continue;
    auto bytes=layout.getTypeAllocSize(record);
    if(bytes.isScalable() || !bytes.getFixedValue() || bytes.getFixedValue()>64)continue;
    uint64_t stride=bytes.getFixedValue();
    auto *rec=recurrence(*load,global);
    auto *start=rec ? dyn_cast<SCEVConstant>(rec->getStart()) : nullptr;
    auto *step=rec && rec->isAffine() ? dyn_cast<SCEVConstant>(rec->getStepRecurrence(se)) : nullptr;
    if(!start || !step || start->getAPInt().getActiveBits()>63 ||
        step->getAPInt().getActiveBits()>63 || step->getAPInt().getZExtValue()!=stride)continue;
    auto *loop=rec->getLoop();auto *latch=loop->getLoopLatch();
    if(!latch || !loop->getLoopPreheader())continue;
    uint64_t initial=start->getAPInt().getZExtValue(),member=initial%stride;
    if(initial>=stride*array->getNumElements())continue;
    const auto *members=layout.getStructLayout(record);
    unsigned field=record->getNumElements();
    for(unsigned i=0;i<record->getNumElements();++i)
      if(members->getElementOffset(i)==member && record->getElementType(i)==load->getType()) {field=i;break;}
    if(field==record->getNumElements())continue;
    bool mandatory=false;
    for(Instruction &candidate:*loop->getHeader()) {
      auto *read=dyn_cast<LoadInst>(&candidate);if(!read || !dt.dominates(read,latch->getTerminator()))continue;
      auto width=layout.getTypeStoreSize(read->getType());
      if(width.isScalable() || !width.getFixedValue() || width.getFixedValue()>stride)continue;
      auto *witness=recurrence(*read,global);
      auto *origin=witness ? dyn_cast<SCEVConstant>(witness->getStart()) : nullptr;
      if(witness && witness->isAffine() && witness->getLoop()==loop && origin &&
          origin->getAPInt().ule(stride-width.getFixedValue()) &&
          witness->getStepRecurrence(se)==rec->getStepRecurrence(se)) {
        mandatory=true;break;
      }
    }
    if(!mandatory)continue;
    Plan plan{load,se.getAddRecExpr(se.getConstant(APInt(64,initial/stride)),
        se.getOne(Type::getInt64Ty(function.getContext())),loop,SCEV::FlagAnyWrap),{}};
    for(unsigned i=0;i<array->getNumElements();++i) {
      auto *row=global->getInitializer()->getAggregateElement(i);
      auto *value=row ? dyn_cast_or_null<ConstantInt>(row->getAggregateElement(field)) : nullptr;
      if(!value || value->getType()!=load->getType()) {plan.values.clear();break;}
      plan.values.push_back(value);
    }
    if(!plan.values.empty())plans.push_back(std::move(plan));
  }
  SCEVExpander expander(se,layout,"record.table.index");
  // Expand every original proof before editing the load graph or CFG.
  for(auto &plan:plans)
    if(expander.isSafeToExpandAt(plan.index,plan.load))
      plan.expanded=expander.expandCodeFor(plan.index,Type::getInt64Ty(function.getContext()),plan.load);
  unsigned changed=0;
  for(auto &plan:plans) {
    if(!plan.expanded)continue;
    IRBuilder<> builder(plan.load);builder.SetCurrentDebugLocation(plan.load->getDebugLoc());
    ConstantInt *fallback=plan.values.front();
    for(auto *value:plan.values)if(value->isZero()) {fallback=value;break;}
    // Outside the actual allocation the original read is undefined. Keep an
    // existing field value there, preserving all initializer value facts.
    Value *result=fallback;
    for(unsigned i=0;i<plan.values.size();++i)
      if(plan.values[i]!=fallback)
        result=builder.CreateSelect(builder.CreateICmpEQ(plan.expanded,builder.getInt64(i)),
            plan.values[i],result,"record.table.value");
    auto *address=dyn_cast<Instruction>(plan.load->getPointerOperand());
    plan.load->replaceAllUsesWith(result);plan.load->eraseFromParent();
    if(address)RecursivelyDeleteTriviallyDeadInstructions(address);
    ++changed;
  }
  if(changed)errs()<<"constant_record_table "<<function.getName()<<" loads="<<changed<<'\n';
  return changed;
}
}
