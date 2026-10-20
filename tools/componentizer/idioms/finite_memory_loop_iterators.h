// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "periodic_read_loops.h"
#include "source_call_field_writes.h"
#include "../native_import_names.h"
#include "affine_read_loop_states.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicsBPF.h"
#include "llvm/IR/PassManager.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/Utils/LoopUtils.h"
#include <set>

namespace ebpfos {
// Finite ordinary source effects with a mustprogress loop. This is not a
// pointee, initialization, lifetime or concurrency contract. All externally
// changing/opaque effects and non-fixed write addresses refuse.
inline std::optional<unsigned> finiteMemoryLoopStateBits(llvm::Loop &loop) {
  using namespace llvm;
  Function &owner=*loop.getHeader()->getParent();
  const auto &layout=owner.getParent()->getDataLayout();
  if (!hasMustProgress(&loop) || !owner.hasFnAttribute(Attribute::NoSync) ||
      layout.getPointerSize(0)!=8 || layout.getIndexSizeInBits(0)!=64 ||
      !loop.getLoopPredecessor() || !loop.getLoopLatch())return std::nullopt;
  // An outer transition includes complete inner traversals. Each inner loop
  // must have its own source progress/state proof before the outer header's
  // state can determine the next transition.
  for (Loop *child:loop.getSubLoops())
    if (!finiteMemoryLoopStateBits(*child))return std::nullopt;
  // Removing the proved natural backedges must leave one acyclic traversal.
  // Otherwise an irreducible interior cycle has uncounted carried state.
  DenseMap<BasicBlock *,Loop *> headers{{loop.getHeader(),&loop}};
  SmallVector<Loop *,8> children(loop.getSubLoops().begin(),loop.getSubLoops().end());
  while(!children.empty()) {
    Loop *child=children.pop_back_val();headers.try_emplace(child->getHeader(),child);
    append_range(children,child->getSubLoops());
  }
  SmallPtrSet<BasicBlock *,32> activeBlocks,finishedBlocks;
  std::function<bool(BasicBlock *)> acyclic=[&](BasicBlock *block) {
    if(finishedBlocks.contains(block))return true;
    if(!activeBlocks.insert(block).second)return false;
    for(BasicBlock *next:successors(block)) {
      if(!loop.contains(next))continue;
      auto known=headers.find(next);
      if(known!=headers.end() && known->second->contains(block))continue;
      if(!acyclic(next))return false;
    }
    activeBlocks.erase(block);finishedBlocks.insert(block);return true;
  };
  for(BasicBlock *block:loop.blocks())if(!acyclic(block))return std::nullopt;
  unsigned bits=0;
  for (PHINode &phi:loop.getHeader()->phis()) {
    unsigned width=phi.getType()->isPointerTy() && !phi.getType()->getPointerAddressSpace() ? 64 :
        phi.getType()->isIntegerTy() ? phi.getType()->getIntegerBitWidth() : 0;
    if (!width || width>64)return std::nullopt;
    if (bits>std::numeric_limits<unsigned>::max()-width)return std::nullopt;
    bits+=width;
  }
  using Address=SourceFieldAddress;
  using Arguments=SmallVector<Address,8>;
  std::set<std::tuple<Value *,int64_t,uint64_t>> cells;
  SmallPtrSet<Function *,8> active;
  auto integerIntrinsic=[](Intrinsic::ID id) {
    switch (id) {
    case Intrinsic::smin:case Intrinsic::smax:case Intrinsic::umin:case Intrinsic::umax:
    case Intrinsic::cttz:case Intrinsic::ctlz:case Intrinsic::ctpop:case Intrinsic::bswap:
    case Intrinsic::fshl:case Intrinsic::fshr:return true;
    default:return false;
    }
  };
  auto address=[&](Value *pointer,const Arguments &arguments)->Address {
    auto result=sourceFieldAddress(pointer,layout);
    if (!result.root || !result.exact)return {};
    if (auto *formal=dyn_cast<Argument>(result.root)) {
      if (formal->getArgNo()>=arguments.size())return {};
      auto actual=arguments[formal->getArgNo()];
      if (!actual.root || !actual.exact)return {};
      __int128 sum=__int128(actual.offset)+result.offset;
      if (sum<std::numeric_limits<int64_t>::min() || sum>std::numeric_limits<int64_t>::max())return {};
      actual.offset=int64_t(sum);return actual;
    }
    if (auto *local=dyn_cast<AllocaInst>(result.root)) {
      if (local->getFunction()!=&owner || !local->isStaticAlloca())return {};
    } else if (!isa<GlobalVariable>(result.root))return {};
    return result;
  };
  std::function<bool(Instruction &,const Arguments &)> inspect;
  inspect=[&](Instruction &instruction,const Arguments &arguments)->bool {
    if (isa<DbgInfoIntrinsic>(instruction))return true;
    for (Value *operand:instruction.operands())
      if (isa<UndefValue>(operand) || isa<PoisonValue>(operand))return false;
    if (auto *load=dyn_cast<LoadInst>(&instruction)) {
      return !load->isAtomic() && !load->isVolatile() &&
          !load->getPointerAddressSpace() &&
          (load->getType()->isIntegerTy() && load->getType()->getIntegerBitWidth()<=64 ||
           load->getType()->isPointerTy() && !load->getType()->getPointerAddressSpace());
    }
    if (auto *store=dyn_cast<StoreInst>(&instruction)) {
      auto *type=store->getValueOperand()->getType();
      if (store->isAtomic() || store->isVolatile() || !type->isIntegerTy() ||
          type->getIntegerBitWidth()>64)return false;
      auto mapped=address(store->getPointerOperand(),arguments);
      auto size=layout.getTypeStoreSize(type);
      if (!mapped.root || !mapped.exact || size.isScalable() ||
          __int128(mapped.offset)+size.getFixedValue()>std::numeric_limits<int64_t>::max())return false;
      if (cells.emplace(mapped.root,mapped.offset,size.getFixedValue()).second) {
        unsigned width=8*size.getFixedValue();
        if (bits>std::numeric_limits<unsigned>::max()-width)return false;
        bits+=width; // Overlapping cells deliberately overcount.
      }
      return true;
    }
    if (auto *call=dyn_cast<CallBase>(&instruction)) {
      if (auto *intrinsic=dyn_cast<IntrinsicInst>(call)) {
        if (!integerIntrinsic(intrinsic->getIntrinsicID()))return false;
        for (Value *operand:call->args())
          if (!operand->getType()->isIntegerTy() || operand->getType()->getIntegerBitWidth()>64)return false;
        return true;
      }
      if (ordinaryCheckedReadCall(*call))return true;
      Function *callee=call->getCalledFunction();
      if (!callee || call->isInlineAsm() || call->hasOperandBundles() || call->isConvergent() ||
          callee->isDeclaration() || callee->isInterposable() || callee->isVarArg() ||
          !callee->hasFnAttribute(Attribute::NoSync) || !callee->hasFnAttribute(Attribute::NoUnwind) ||
          call->getFunctionType()!=callee->getFunctionType() ||
          call->getCallingConv()!=callee->getCallingConv() || !active.insert(callee).second)return false;
      auto finish=make_scope_exit([&]{active.erase(callee);});
      Arguments actual;
      for (Value *value:call->args())actual.push_back(value->getType()->isPointerTy() ? address(value,arguments) : Address{});
      for (Instruction &body:instructions(*callee))if (!inspect(body,actual))return false;
      return true;
    }
    // Integral address words remain deterministic state, without becoming
    // capabilities. Writes through reconstructed addresses still need the
    // existing fixed-cell proof; the verifier checks every eventual access.
    if(auto *cast=dyn_cast<PtrToIntInst>(&instruction))
      return !cast->getOperand(0)->getType()->getPointerAddressSpace() &&
          !layout.isNonIntegralPointerType(cast->getOperand(0)->getType()) &&
          cast->getType()->getIntegerBitWidth()<=64;
    if(auto *cast=dyn_cast<IntToPtrInst>(&instruction))
      return !cast->getAddressSpace() && !layout.isNonIntegralPointerType(cast->getType()) &&
          cast->getOperand(0)->getType()->getIntegerBitWidth()<=64;
    // No allocation, freeze/nondeterministic value, synchronization,
    // exception edges or otherwise opaque instructions.
    return isa<PHINode>(instruction) || isa<BinaryOperator>(instruction) ||
        isa<TruncInst>(instruction) || isa<ZExtInst>(instruction) || isa<SExtInst>(instruction) ||
        isa<GetElementPtrInst>(instruction) || isa<ICmpInst>(instruction) ||
        isa<SelectInst>(instruction) || isa<BranchInst>(instruction) ||
        isa<SwitchInst>(instruction) || isa<ReturnInst>(instruction);
  };
  Arguments arguments;
  for (Argument &argument:owner.args())arguments.push_back(argument.getType()->isPointerTy() ?
      Address{&argument,0,std::nullopt,true} : Address{});
  active.insert(&owner);
  for (BasicBlock *block:loop.blocks())for (Instruction &instruction:*block)
    if (!inspect(instruction,arguments))return std::nullopt;
  if(cells.empty())
    if(auto period=affineReadLoopStateBits(loop))bits=std::min(bits,*period);
  // With no writes, the carried state alone is complete. The same argument
  // applies to several integer or pointer PHIs, not just one modular counter.
  return bits ? std::optional<unsigned>(bits) : std::nullopt;
}

struct FiniteMemoryLoopIterators : llvm::PassInfoMixin<FiniteMemoryLoopIterators> {
  static bool lower(llvm::Function &source,llvm::Loop &loop,unsigned bits,
                    llvm::DominatorTree &dominance,llvm::LoopInfo &loops,
                    unsigned digitBits=23) {
    using namespace llvm;
    // An implementation/stack selection limit, never a source work limit.
    if (!digitBits || digitBits>23 || bits>24*digitBits)return false;
    unsigned digits=(bits+digitBits-1)/digitBits;
    auto *result=source.getReturnType();
    if (!digits || digits>24 || source.isVarArg() ||
        (!result->isVoidTy() && !result->isIntegerTy() &&
         (!result->isPointerTy() || result->getPointerAddressSpace())))return false;
    BasicBlock *preheader=loop.getLoopPreheader(),*latch=loop.getLoopLatch(),*header=loop.getHeader();
    if (!latch || (!preheader && !loop.getLoopPredecessor()))return false;
    auto *edge=dyn_cast<BranchInst>(latch->getTerminator());
    if (!edge || !edge->isConditional() ||
        edge->getSuccessor(0)!=header && edge->getSuccessor(1)!=header)return false;
    BasicBlock *sourceExit=edge->getSuccessor(edge->getSuccessor(0)==header ? 1 : 0);
    if (loop.contains(sourceExit))return false;
    SmallVector<std::pair<PHINode *,Value *>,4> exhaustedValues;
    for (PHINode &phi:sourceExit->phis())
      exhaustedValues.emplace_back(&phi,phi.getIncomingValueForBlock(latch));
    for (BasicBlock *block:loop.blocks())if (block->isEHPad() ||
        isa<InvokeInst>(block->getTerminator()) || isa<CallBrInst>(block->getTerminator()) ||
        isa<IndirectBrInst>(block->getTerminator()) || isa<UnreachableInst>(block->getTerminator()))return false;
    Module &module=*source.getParent();LLVMContext &context=module.getContext();
    auto *ptr=PointerType::getUnqual(context);auto *i32=Type::getInt32Ty(context);
    auto *newType=FunctionType::get(i32,{ptr,i32,i32},false);
    auto *nextType=FunctionType::get(ptr,{ptr},false);
    auto *destroyType=FunctionType::get(Type::getVoidTy(context),{ptr},false);
    auto initializeName=nativeImportName(module,"bpf_iter_num_new",newType);
    auto nextName=nativeImportName(module,"bpf_iter_num_next",nextType);
    auto destroyName=nativeImportName(module,"bpf_iter_num_destroy",destroyType);
    if (!initializeName || !nextName || !destroyName)return false;
    if (!preheader)preheader=SplitEdge(loop.getLoopPredecessor(),header,&dominance,&loops);
    auto *original=source.getSubprogram();DIBuilder debug(module,true);
    auto *file=original ? original->getFile() : debug.createFile("finite_memory_loop_iterators", ".");
    auto *unit=original ? original->getUnit() : debug.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM source loop bounds",false,"",0);
    auto *word=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
    auto *integer=debug.createBasicType("int",32,dwarf::DW_ATE_signed);
    auto *member=debug.createMemberType(unit,"data",file,1,64,64,0,DINode::FlagZero,word);
    auto *iterator=debug.createStructType(unit,"bpf_iter_num",file,1,64,64,DINode::FlagZero,nullptr,debug.getOrCreateArray({member}));
    auto *iteratorPointer=debug.createPointerType(iterator,64);
    auto declaration=[&](StringRef name,FunctionType *type,ArrayRef<Metadata *> types) {
      auto *function=cast<Function>(module.getOrInsertFunction(name,type).getCallee());
      function->setSection(".ksyms");function->setDSOLocal(true);
      if (!function->getSubprogram())function->setSubprogram(debug.createFunction(unit,name,name,file,1,
          debug.createSubroutineType(debug.getOrCreateTypeArray(types)),1,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
      return function;
    };
    auto *initialize=declaration(*initializeName,newType,{integer,iteratorPointer,integer,integer});
    auto *next=declaration(*nextName,nextType,{debug.createPointerType(integer,64),iteratorPointer});
    auto *destroy=declaration(*destroyName,destroyType,{nullptr,iteratorPointer});
    // Legalization may carry unobserved high register bits for a narrow LLVM
    // PHI. Keep its complete source word canonical on the actual BPF backedge,
    // rather than asking the verifier to discover a wider target-word cycle.
    // The stock passthrough intrinsic preserves this zero-extension through
    // instruction selection; it emits no additional call or memory effect.
    for(PHINode &phi:header->phis())if(phi.getType()->isIntegerTy() &&
        phi.getType()->getIntegerBitWidth()<32) {
      IRBuilder<> normalize(latch->getTerminator());
      normalize.SetCurrentDebugLocation(phi.getDebugLoc());
      auto *word=normalize.getInt32Ty();
      auto *keep=Intrinsic::getDeclaration(&module,Intrinsic::bpf_passthrough,{word,word});
      Value *value=normalize.CreateZExt(phi.getIncomingValueForBlock(latch),word);
      value=normalize.CreateCall(keep,{normalize.getInt32(0),value});
      phi.setIncomingValue(phi.getBasicBlockIndex(latch),normalize.CreateTrunc(value,phi.getType()));
    }
    IRBuilder<> allocation(&*source.getEntryBlock().getFirstInsertionPt());
    auto *storage=allocation.CreateAlloca(ArrayType::get(allocation.getInt64Ty(),digits),nullptr,"loop.iterators");
    storage->setAlignment(Align(8));
    auto location=original ? DILocation::get(context,original->getLine(),0,original) : nullptr;
    auto object=[&](IRBuilder<> &builder,unsigned digit) {
      return builder.CreateConstGEP1_64(builder.getInt64Ty(),storage,digit);
    };
    auto initializeDigit=[&](IRBuilder<> &builder,unsigned digit) {
      unsigned width=std::min(digitBits,bits-digitBits*digit);
      builder.CreateCall(initialize,{object(builder,digit),builder.getInt32(0),builder.getInt32(1u<<width)});
    };
    IRBuilder<> entry(preheader->getTerminator());entry.SetCurrentDebugLocation(location);
    for(unsigned digit=0;digit<digits;++digit)initializeDigit(entry,digit);
    SmallVector<std::pair<BasicBlock *,BasicBlock *>,4> exits;loop.getExitEdges(exits);
    std::set<std::pair<BasicBlock *,BasicBlock *>> cleaned;
    for(auto [from,to]:exits) {
      if(!cleaned.emplace(from,to).second)continue;
      auto *cleanup=SplitBlockPredecessors(to,{from},".iterator.cleanup",&dominance,&loops);
      IRBuilder<> builder(cleanup->getTerminator());
      builder.SetCurrentDebugLocation(location);
      for(unsigned digit=digits;digit-->0;)builder.CreateCall(destroy,{object(builder,digit)});
    }
    for(BasicBlock *block:loop.blocks())if(auto *ret=dyn_cast<ReturnInst>(block->getTerminator())) {
      IRBuilder<> builder(ret);builder.SetCurrentDebugLocation(location);
      for(unsigned digit=digits;digit-->0;)builder.CreateCall(destroy,{object(builder,digit)});
    }
    auto *resume=BasicBlock::Create(context,"loop.resume",&source,header);
    IRBuilder<> resumeBuilder(resume);resumeBuilder.CreateBr(header);
    for(PHINode &phi:header->phis())phi.setIncomingBlock(phi.getBasicBlockIndex(latch),resume);
    SmallVector<BasicBlock *,24> advance;
    for(unsigned digit=0;digit<digits;++digit)advance.push_back(BasicBlock::Create(context,"loop.advance",&source,resume));
    for(unsigned digit=0;digit<digits;++digit) {
      auto *accepted=digit ? BasicBlock::Create(context,"loop.carry",&source,resume) : resume;
      auto *exhausted=BasicBlock::Create(context,"loop.exhausted",&source,resume);
      IRBuilder<> builder(advance[digit]);builder.SetCurrentDebugLocation(location);
      auto *value=builder.CreateCall(next,{object(builder,digit)});
      builder.CreateCondBr(builder.CreateICmpNE(value,ConstantPointerNull::get(ptr)),accepted,exhausted);
      if(digit) {
        IRBuilder<> carry(accepted);carry.SetCurrentDebugLocation(location);
        for(unsigned lower=0;lower<digit;++lower)initializeDigit(carry,lower);
        carry.CreateBr(resume);
      }
      IRBuilder<> empty(exhausted);empty.SetCurrentDebugLocation(location);
      empty.CreateCall(destroy,{object(empty,digit)});
      if(digit+1<digits)empty.CreateBr(advance[digit+1]);
      else {
        // There are at least 2^bits successful advances. A defined source
        // execution leaves before its finite header state can repeat.
        // Keep the source's outside cleanup on the statically impossible
        // exhaustion edge too; do not introduce an early function return
        // that could erase an outstanding verifier resource obligation.
        empty.CreateBr(sourceExit);
        for(auto [phi,value]:exhaustedValues)phi->addIncoming(value,exhausted);
      }
    }
    for(unsigned successor=0;successor<2;++successor)
      if(edge->getSuccessor(successor)==header)edge->setSuccessor(successor,advance.front());
    for(auto attribute:{Attribute::Memory,Attribute::NoSync,Attribute::NoFree,Attribute::WillReturn,Attribute::MustProgress})
      source.removeFnAttr(attribute);
    debug.finalize();
    errs()<<"finite_memory_loop_iterator "<<source.getName()<<" state_bits="<<bits<<" digits="<<digits<<'\n';
    return true;
  }
  llvm::PreservedAnalyses run(llvm::Module &module,llvm::ModuleAnalysisManager &analyses) {
    using namespace llvm;
    auto &functions=analyses.getResult<FunctionAnalysisManagerModuleProxy>(module).getManager();
    struct Plan {
      Function *function;
      SmallVector<std::pair<BasicBlock *,unsigned>,4> loops;
    };
    SmallVector<Plan,8> plans;
    for(Function &function:module) {
      if(function.isDeclaration())continue;
      auto &loops=functions.getResult<LoopAnalysis>(function);
      auto sourceLoops=loops.getLoopsInPreorder();
      if(sourceLoops.empty())continue;
      auto &evolution=functions.getResult<ScalarEvolutionAnalysis>(function);
      Plan plan{&function,{}};unsigned digits=0;
      for(Loop *loop:sourceLoops) {
        if(isa<SCEVConstant>(evolution.getConstantMaxBackedgeTakenCount(loop)))continue;
        // Keep the established single-loop periodic representation exact.
        // In a multi-loop function, plan all unbounded source loops before
        // iterator calls change the function's memory attributes.
        if(sourceLoops.size()==1 && periodicReadLoopBound(*loop))continue;
        auto bits=finiteMemoryLoopStateBits(*loop);
        auto *latch=loop->getLoopLatch();
        auto *edge=latch ? dyn_cast<BranchInst>(latch->getTerminator()) : nullptr;
        if(!bits || !edge || !edge->isConditional() ||
            edge->getSuccessor(0)!=loop->getHeader() && edge->getSuccessor(1)!=loop->getHeader()) {
          continue;
        }
        if(loop->contains(edge->getSuccessor(edge->getSuccessor(0)==loop->getHeader() ? 1 : 0))) {
          continue;
        }
        if(*bits>24*23 || digits>24-(*bits+22)/23)continue;
        digits+=(*bits+22)/23;
        plan.loops.emplace_back(loop->getHeader(),*bits);
      }
      if(!plan.loops.empty())plans.push_back(std::move(plan));
    }
    bool changed=false;
    for(auto &plan:plans)for(auto [header,bits]:llvm::reverse(plan.loops)) {
      auto &loops=functions.getResult<LoopAnalysis>(*plan.function);
      Loop *loop=loops.getLoopFor(header);
      if(!loop || loop->getHeader()!=header)continue;
      changed|=lower(*plan.function,*loop,bits,
          functions.getResult<DominatorTreeAnalysis>(*plan.function),loops);
      functions.invalidate(*plan.function,PreservedAnalyses::none());
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
// Keep large source-bounded loops inline when pointer results, looping callees
// or callback grouping would consume additional call frames. The original
// bound, exits, argument contracts and pointer SSA stay in the source function.
struct SourceLoopIterators : llvm::PassInfoMixin<SourceLoopIterators> {
  llvm::PreservedAnalyses run(llvm::Module &module,llvm::ModuleAnalysisManager &analyses) {
    using namespace llvm;
    auto &functions=analyses.getResult<FunctionAnalysisManagerModuleProxy>(module).getManager();
    struct Plan {Function *function;BasicBlock *header;unsigned bits;};
    SmallVector<Plan,8> plans;
    for(Function &function:module) {
      bool pointerResult=function.getReturnType()->isPointerTy() &&
          !function.getReturnType()->getPointerAddressSpace();
      if(function.isDeclaration() || function.isVarArg() ||
          (!function.getReturnType()->isVoidTy() && !function.getReturnType()->isIntegerTy() &&
           !pointerResult))continue;
      auto &loops=functions.getResult<LoopAnalysis>(function);
      auto all=loops.getLoopsInPreorder();
      if(all.size()!=1 || !all.front()->getSubLoops().empty())continue;
      auto *latch=all.front()->getLoopLatch();
      auto *edge=latch ? dyn_cast<BranchInst>(latch->getTerminator()) : nullptr;
      if(!edge || !edge->isConditional() ||
          (edge->getSuccessor(0)!=all.front()->getHeader() &&
           edge->getSuccessor(1)!=all.front()->getHeader()))continue;
      bool callingLoop=false;
      for(Instruction &instruction:instructions(function))
        if(auto *call=dyn_cast<CallBase>(&instruction))
          if(auto *callee=call->getCalledFunction();callee && !callee->isDeclaration() &&
              callee!=&function && !functions.getResult<LoopAnalysis>(*callee).empty())
            callingLoop=true;
      // A callback cannot transport a pointer result through scalar saved
      // state. Keep the proved source loop and pointer PHIs in this function,
      // using the same inline iterator representation as loop-calling bodies.
      auto &evolution=functions.getResult<ScalarEvolutionAnalysis>(function);
      auto *maximum=dyn_cast<SCEVConstant>(evolution.getConstantMaxBackedgeTakenCount(all.front()));
      if(!maximum || maximum->getAPInt().getActiveBits()>64 ||
          maximum->getAPInt().ult(8192))continue;
      // bpf_loop accepts at most 2^23 callbacks. A larger proved source
      // traversal would require nested callbacks, in addition to source calls
      // and the outlined step/read helpers. Express that same finite bound
      // with inline numeric iterators instead; change no verifier limit.
      bool groupedCallbacks=maximum->getAPInt().uge(uint64_t(1)<<23);
      if(!callingLoop && !pointerResult && !groupedCallbacks)continue;
      plans.push_back({&function,all.front()->getHeader(),maximum->getAPInt().getActiveBits()});
    }
    bool changed=false;
    for(auto plan:plans) {
      auto &loops=functions.getResult<LoopAnalysis>(*plan.function);
      auto &dominance=functions.getResult<DominatorTreeAnalysis>(*plan.function);
      auto *loop=loops.getLoopFor(plan.header);
      if(!loop || loop->getHeader()!=plan.header)continue;
      bool inserted=!loop->getLoopPreheader();
      if(inserted && !InsertPreheaderForLoop(loop,&dominance,&loops,nullptr,false))continue;
      bool lowered=FiniteMemoryLoopIterators::lower(*plan.function,*loop,plan.bits,dominance,loops);
      if(inserted || lowered) {
        changed=true;functions.invalidate(*plan.function,PreservedAnalyses::none());
      }
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace ebpfos
