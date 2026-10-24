// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "llvm/Analysis/ConstantFolding.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/Transforms/Utils/CodeExtractor.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Transforms/Utils/ScalarEvolutionExpander.h"
#include "llvm/Transforms/Utils/Local.h"

namespace ebpfos {
// Fold the actual zero sentinel of an immutable record walk. The source reads
// the next row and tests it on every path to the backedge; the cursor starts at the
// complete allocation and advances exactly one row. Keep that same recurrence
// as a scalar row and a GEP, so the stock verifier sees the terminating index
// and the existing global pointer origin together. No trip cap is introduced.
inline unsigned lowerConstantRecordSentinels(llvm::Function &function,
                                             llvm::FunctionAnalysisManager &analyses) {
  using namespace llvm;
  auto &se=analyses.getResult<ScalarEvolutionAnalysis>(function);
  auto &dt=analyses.getResult<DominatorTreeAnalysis>(function);
  const auto &layout=function.getParent()->getDataLayout();
  struct Plan {
    LoadInst *load; ICmpInst *test; PHINode *cursor; GlobalVariable *global;
    ArrayType *array; const Loop *loop; uint64_t stop; Value *expanded=nullptr;
  };
  SmallVector<Plan,4> plans;
  for(Instruction &instruction:instructions(function)) {
    auto *load=dyn_cast<LoadInst>(&instruction);
    if(!load || load->isVolatile() || load->isAtomic() ||
        load->getPointerAddressSpace())continue;
    Type *type=load->getType();
    if(!(type->isIntegerTy(8) || type->isIntegerTy(16) || type->isIntegerTy(32) ||
         type->isIntegerTy(64) || (type->isPointerTy() &&
         type->getPointerAddressSpace()==0 && !layout.isNonIntegralPointerType(type))))continue;
    ICmpInst *test=nullptr;BranchInst *branch=nullptr;
    for(User *user:load->users()) {
      auto *compare=dyn_cast<ICmpInst>(user);
      if(!compare || !compare->isEquality() || !compare->hasOneUse())continue;
      auto *zero=dyn_cast<Constant>(compare->getOperand(compare->getOperand(0)==load ? 1 : 0));
      auto *candidate=dyn_cast<BranchInst>(*compare->user_begin());
      if(!zero || !zero->isNullValue() || !candidate || !candidate->isConditional())continue;
      // More than one termination candidate is deliberately left intact.
      if(test) {test=nullptr;break;}
      test=compare;branch=candidate;
    }
    if(!test)continue;
    auto *address=se.getSCEV(load->getPointerOperand());
    auto *base=dyn_cast<SCEVUnknown>(se.getPointerBase(address));
    auto *global=base ? dyn_cast<GlobalVariable>(base->getValue()) : nullptr;
    auto *array=global ? dyn_cast<ArrayType>(global->getValueType()) : nullptr;
    auto *record=array ? dyn_cast<StructType>(array->getElementType()) : nullptr;
    if(!record || record->isOpaque() || !global->isConstant() ||
        !global->hasDefinitiveInitializer() || global->isThreadLocal() ||
        global->getAddressSpace() || !array->getNumElements() ||
        array->getNumElements()>4096)continue;
    auto bytes=layout.getTypeAllocSize(record);
    if(bytes.isScalable() || !bytes.getFixedValue())continue;
    uint64_t stride=bytes.getFixedValue();
    if(stride>uint64_t(INT64_MAX)/array->getNumElements())continue;
    auto *rec=dyn_cast<SCEVAddRecExpr>(se.getMinusSCEV(address,base));
    auto *start=rec ? dyn_cast<SCEVConstant>(rec->getStart()) : nullptr;
    auto *step=rec && rec->isAffine() ? dyn_cast<SCEVConstant>(rec->getStepRecurrence(se)) : nullptr;
    if(!start || !step || start->getAPInt().getActiveBits()>63 ||
        step->getAPInt().getActiveBits()>63 || step->getAPInt().getZExtValue()!=stride)continue;
    auto *loop=rec->getLoop();auto *latch=loop->getLoopLatch();
    if(!latch ||
        !loop->contains(branch->getParent()) ||
        !dt.dominates(branch->getParent(),latch) ||
        !dt.dominates(load,branch))continue;
    unsigned backedge=test->getPredicate()==CmpInst::ICMP_NE ? 0 : 1;
    if(!loop->contains(branch->getSuccessor(backedge)) ||
        loop->contains(branch->getSuccessor(1-backedge)))continue;
    uint64_t initial=start->getAPInt().getZExtValue();
    // Only the next row of the complete allocation witnesses this walk.
    // Middle starts, skipped rows and arbitrary wrapped cursors stay intact.
    if(initial<stride || initial/stride!=1)continue;
    uint64_t member=initial%stride;
    PHINode *cursor=nullptr;
    for(PHINode &phi:loop->getHeader()->phis()) {
      if(!phi.getType()->isPointerTy() || phi.getType()->getPointerAddressSpace() ||
          layout.isNonIntegralPointerType(phi.getType()))continue;
      auto *offset=dyn_cast<SCEVAddRecExpr>(se.getMinusSCEV(se.getSCEV(&phi),base));
      if(offset && offset->isAffine() && offset->getLoop()==loop &&
          offset->getStart()->isZero() && offset->getStepRecurrence(se)==step) {
        cursor=&phi;break;
      }
    }
    if(!cursor)continue;
    uint64_t stop=array->getNumElements();
    for(uint64_t row=1;row<array->getNumElements();++row) {
      auto *value=ConstantFoldLoadFromConstPtr(
          global,type,APInt(64,row*stride+member),layout);
      if(!value) {stop=array->getNumElements();break;}
      if(value->isNullValue()) {stop=row;break;}
      // An unresolved weak address, undef or poison is not a nonzero row.
      if(!isKnownNonZero(value,layout)) {stop=array->getNumElements();break;}
    }
    // Absence of a concrete terminator does not supply a bound.
    if(stop==array->getNumElements())continue;
    // Two source exits can test different fields of the same cursor. One
    // exact recurrence suffices; do not schedule the same PHI for erasure twice.
    if(llvm::any_of(plans,[&](const Plan &plan){return plan.cursor==cursor;}))continue;
    plans.push_back({load,test,cursor,global,array,loop,stop});
  }
  // The existing entry edge may also exit before the walk. Build the exact
  // zero-based row recurrence directly; a dedicated preheader is unnecessary.
  // Every continuing source iteration crosses the sentinel test and latch.
  for(auto &plan:plans) {
    auto *header=plan.loop->getHeader();auto *latch=plan.loop->getLoopLatch();
    auto *row=PHINode::Create(Type::getInt64Ty(function.getContext()),
        pred_size(header),"record.sentinel.row",&header->front());
    IRBuilder<> builder(latch->getTerminator());
    Value *next=builder.CreateAdd(row,builder.getInt64(1),"record.sentinel.next");
    for(BasicBlock *predecessor:predecessors(header))
      row->addIncoming(predecessor==latch ? next : builder.getInt64(0),predecessor);
    plan.expanded=row;
  }
  unsigned changed=0;
  for(auto &plan:plans) {
    if(!plan.expanded)continue;
    IRBuilder<> builder(plan.test);builder.SetCurrentDebugLocation(plan.test->getDebugLoc());
    Value *again=builder.CreateICmpULT(builder.CreateAdd(plan.expanded,builder.getInt64(1)),
        builder.getInt64(plan.stop),"record.sentinel.more");
    if(plan.test->getPredicate()==CmpInst::ICMP_EQ)again=builder.CreateNot(again);
    plan.test->getParent()->getTerminator()->setMetadata("ebpfos.constant.record.sentinel",
        MDNode::get(function.getContext(),{}));
    plan.test->replaceAllUsesWith(again);plan.test->eraseFromParent();
    // The sentinel value may also feed the next row's payload. Only remove
    // the read when the replaced termination test was its last use.
    if(plan.load->use_empty())RecursivelyDeleteTriviallyDeadInstructions(plan.load);
    builder.SetInsertPoint(&*plan.cursor->getParent()->getFirstInsertionPt());
    Value *pointer=builder.CreateGEP(plan.array,plan.global,
        {builder.getInt64(0),plan.expanded},"record.sentinel.pointer");
    plan.cursor->replaceAllUsesWith(pointer);plan.cursor->eraseFromParent();
    ++changed;
  }
  if(changed)errs()<<"constant_record_sentinel "<<function.getName()<<" tests="<<changed<<'\n';
  return changed;
}

// Keep a nested read-only per-record predicate as an ordinary callable body.
// The caller retains the real scalar sentinel recurrence and every update.
// CodeExtractor preserves the region's exits; no output slots or
// special verifier contracts are introduced by this source transformation.
inline unsigned outlineConstantRecordPredicates(llvm::Function &function,
                                                llvm::FunctionAnalysisManager &analyses) {
  using namespace llvm;
  auto &loops=analyses.getResult<LoopAnalysis>(function);
  auto &dt=analyses.getResult<DominatorTreeAnalysis>(function);
  for(Loop *loop:loops.getLoopsInPreorder()) {
    auto *latch=loop->getLoopLatch();auto *header=loop->getHeader();
    if(!latch || !latch->getTerminator()->getMetadata("ebpfos.constant.record.sentinel") ||
        loop->getSubLoops().empty())continue;
    auto *branch=dyn_cast<BranchInst>(header->getTerminator());
    if(!branch || !branch->isConditional())continue;
    BasicBlock *entry=nullptr;
    for(BasicBlock *successor:branch->successors())
      if(loop->contains(successor) && successor!=header && successor!=latch) {
        if(entry) {entry=nullptr;break;}entry=successor;
      }
    if(!entry)continue;
    SmallVector<BasicBlock *,16> blocks{entry};bool eligible=true;
    unsigned instructions=0;
    for(BasicBlock *block:loop->blocks()) {
      if(block==header || block==latch)continue;
      if(!dt.dominates(entry,block)) {eligible=false;break;}
      if(block!=entry)blocks.push_back(block);
      for(Instruction &instruction:*block) {
        ++instructions;
        bool writes=instruction.mayWriteToMemory();
        if(auto *call=dyn_cast<CallBase>(&instruction)) {
          // Source preparation may already have outlined a load. Inspect the
          // ordinary generated reader body; its conservative call attributes
          // do not by themselves mean that it performs a store.
          if(auto *callee=call->getCalledFunction();writes && callee &&
              callee->hasFnAttribute("ebpfos.checked.read") && !callee->isDeclaration()) {
            writes=false;
            for(Instruction &read:llvm::instructions(callee))
              if(read.mayWriteToMemory())writes=true;
          }
          if(call->cannotDuplicate() || call->isConvergent())eligible=false;
        }
        if(writes || isa<AllocaInst>(instruction))eligible=false;
      }
    }
    if(!eligible || instructions>512)continue;
    CodeExtractor extractor(blocks,&dt,false,nullptr,nullptr,nullptr,false,false,
                            nullptr,"record.predicate");
    if(!extractor.isEligible())continue;
    SetVector<Value *> inputs,outputs,allocas;
    extractor.findInputsOutputs(inputs,outputs,allocas);
    // An SSA result needs an output slot. Leave such regions intact; this
    // rule outlines only exit predicates, with no generated write interface.
    if(!outputs.empty() || inputs.size()>5)continue;
    for(Value *input:inputs) {
      Type *type=input->getType();
      if(!(type->isIntegerTy() && type->getIntegerBitWidth()<=64) &&
          !(type->isPointerTy() && type->getPointerAddressSpace()==0))eligible=false;
    }
    if(!eligible)continue;
    CodeExtractorAnalysisCache cache(function);
    auto *helper=extractor.extractCodeRegion(cache);
    if(!helper)continue;
    helper->setLinkage(GlobalValue::ExternalLinkage);helper->setVisibility(GlobalValue::DefaultVisibility);
    helper->setDSOLocal(true);helper->addFnAttr(Attribute::NoInline);
    Module &module=*function.getParent();
    if(!module.getModuleFlag("Debug Info Version"))
      module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    DIBuilder debug(module,true);
    auto *file=debug.createFile("immutable-record-predicates",".");
    auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"eBPFOS record lowering",true,"",0);
    auto describe=[&](Type *type)->DIType * {
      if(type->isVoidTy())return nullptr;
      if(type->isPointerTy())return debug.createPointerType(nullptr,64);
      return type->isIntegerTy() ? debug.createBasicType("record_scalar",
          type->getIntegerBitWidth(),dwarf::DW_ATE_unsigned) : nullptr;
    };
    SmallVector<Metadata *,8> types{describe(helper->getReturnType())};
    for(Argument &argument:helper->args())types.push_back(describe(argument.getType()));
    auto *scope=debug.createFunction(file,helper->getName(),helper->getName(),file,1,
        debug.createSubroutineType(debug.getOrCreateTypeArray(types)),1,DINode::FlagPrototyped,
        DISubprogram::SPFlagDefinition);
    scope->replaceUnit(unit);
    if(helper->getSubprogram())rebaseDebugSubprogram(*helper,scope);
    else {
      helper->setSubprogram(scope);
      for(Instruction &instruction:llvm::instructions(helper))
        instruction.setDebugLoc(DILocation::get(function.getContext(),1,0,scope));
    }
    debug.finalize();
    errs()<<"constant_record_predicate "<<function.getName()<<" helper="<<helper->getName()<<'\n';
    return 1; // extraction invalidates LoopInfo; revisit other loops next pass.
  }
  return 0;
}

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
