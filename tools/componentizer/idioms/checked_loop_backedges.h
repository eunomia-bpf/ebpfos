// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "checked_compile_scope.h"
#include "checked_task_fault.h"
#include "checked_file_fault.h"
#include "../component_link/exception_paths.h"
#include "../btf_image.h"
#include "../native_set/compiler_imports.h"
#include "checked_loop_iterator_state.h"
#include "../plan/koperation_binding.h"
#include "../plan/asm_terminal_trap.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"

namespace ebpfos {
// Preserve source-proved bounds and whole-function register state. Unknown
// backedges get the stock timed escape, with an explicit terminal failure;
// they acquire no fabricated source bound or resumable state.
struct CheckedLoopBackedges : llvm::PassInfoMixin<CheckedLoopBackedges> {
  // A nearby escape trampoline uses stock JMP32 JA for the distant failure
  // target. Never truncate a forward label to a signed sixteen-bit offset.
  static constexpr const char *assembly =
      "1:.byte 0xe5,0,1,0; .long 0\n"
      ".byte 0x05,0,1,0; .long 0\n"
      ".byte 0x06,0,0,0; .long (${0:l} - 1b - 24) / 8";
  // Optimization may merge the empty continuation into a populated header.
  // Recognizing the emitted instruction ABI does not require that old CFG.
  static bool operation(const llvm::CallBase &call) {
    using namespace llvm;
    auto *branch=dyn_cast<CallBrInst>(&call);
    auto *code=branch ? dyn_cast<InlineAsm>(branch->getCalledOperand()) : nullptr;
    return code && code->getAsmString()==assembly &&
        code->getConstraintString()=="!i" && code->hasSideEffects() &&
        code->getDialect()==InlineAsm::AD_ATT && !code->canThrow() &&
        !call.arg_size() && call.getType()->isVoidTy() &&
        !call.getNumOperandBundles() && branch->getNumIndirectDests()==1;
  }
  static bool guarded(llvm::BasicBlock *latch,llvm::BasicBlock *header) {
    using namespace llvm;
    if (auto *branch=dyn_cast<CallBrInst>(latch->getTerminator()))
      if (operation(*branch) && branch->getDefaultDest()==header) return true;
    if(latch->size()!=1)return false;
    auto *gate=latch->getSinglePredecessor();
    auto *branch=gate ? dyn_cast<CallBrInst>(gate->getTerminator()) : nullptr;
    return branch && operation(*branch) && branch->getDefaultDest()==latch;
  }
  // A source unsigned upper test on an OR also bounds each operand.
  // Keep an existing no-wrap induction whole when SCEV cannot recover that
  // relation through the combined bitmap/counter condition. Add no counter.
  static bool sourceRank(llvm::Loop &loop) {
    using namespace llvm;
    auto *latch=loop.getLoopLatch();
    auto *branch=latch ? dyn_cast<BranchInst>(latch->getTerminator()) : nullptr;
    if(!branch || !branch->isConditional())return false;
    unsigned continuing=branch->getSuccessor(0)==loop.getHeader() ? 0 : 1;
    if(branch->getSuccessor(continuing)!=loop.getHeader() ||
        loop.contains(branch->getSuccessor(1-continuing)))return false;
    auto *comparison=dyn_cast<ICmpInst>(branch->getCondition());
    auto *limit=comparison ? dyn_cast<ConstantInt>(comparison->getOperand(1)) : nullptr;
    if(!limit || limit->isMinusOne())return false;
    auto predicate=continuing ? comparison->getInversePredicate() : comparison->getPredicate();
    if(predicate!=ICmpInst::ICMP_ULE && predicate!=ICmpInst::ICMP_ULT)return false;
    SmallVector<Value *,4> values{comparison->getOperand(0)};
    while(!values.empty()) {
      auto *value=values.pop_back_val();auto *operation=dyn_cast<BinaryOperator>(value);
      if(operation && operation->getOpcode()==Instruction::Or) {
        values.push_back(operation->getOperand(0));values.push_back(operation->getOperand(1));continue;
      }
      if(!operation || operation->getOpcode()!=Instruction::Add || !operation->hasNoUnsignedWrap())continue;
      auto *step=dyn_cast<ConstantInt>(operation->getOperand(1));
      auto *phi=dyn_cast<PHINode>(operation->getOperand(0));
      if(!step || step->isZero() || !phi || phi->getParent()!=loop.getHeader() ||
          phi->getNumIncomingValues()!=2 || phi->getIncomingValueForBlock(latch)!=operation)continue;
      unsigned outside=phi->getIncomingBlock(0)==latch ? 1 : 0;
      if(!loop.contains(phi->getIncomingBlock(outside)) &&
          isa<ConstantInt>(phi->getIncomingValue(outside)))return true;
    }
    return false;
  }
  llvm::PreservedAnalyses run(llvm::Module &module,llvm::ModuleAnalysisManager &analyses) {
    using namespace llvm;
    auto &functions=analyses.getResult<FunctionAnalysisManagerModuleProxy>(module).getManager();
    auto callbacks=component_link::exceptionCallbackClosure(module);
    SmallPtrSet<Function *,16> failureFunctions;
    unsigned checked=0,proved=0;
    for(Function &function:module)if(!function.isDeclaration() && checkedCompileFunction(function)) {
      auto &loops=functions.getResult<LoopAnalysis>(function);
      auto &evolution=functions.getResult<ScalarEvolutionAnalysis>(function);
      SmallVector<std::pair<BasicBlock *,BasicBlock *>,8> edges;
      for(Loop *loop:loops.getLoopsInPreorder()) {
        // Only a concrete source proof qualifies. Neither mustprogress nor
        // a guessed workload limit says how many source iterations execute.
        if(isa<SCEVConstant>(evolution.getConstantMaxBackedgeTakenCount(loop)) || sourceRank(*loop)) {
          ++proved;continue;
        }
        SmallVector<BasicBlock *,4> latches;loop->getLoopLatches(latches);
        for(BasicBlock *latch:latches)
          if(!guarded(latch,loop->getHeader()))edges.push_back({latch,loop->getHeader()});
      }
      if(edges.empty())continue;
      const char *path=std::getenv("EBPFOS_TYPE_BTF");
      if(!path)
        report_fatal_error("checked loop backedges require matching-image bindings");
      BTF image(path);
      // An escape is an extra exit. Compiler-owned iterator references must
      // be released there too; source normal-exit cleanup does not dominate it.
      CheckedLoopIteratorState iterators(function);
      SmallVector<std::pair<BasicBlock *,BasicBlock *>,8> planned;
      for(auto edge:edges) {
        if(!iterators.knownAt(edge.first)) {
          errs()<<"checked_loop_backedges unresolved_iterator_state "
                <<function.getName()<<'\n';
          continue;
        }
        planned.push_back(edge);
      }
      if(planned.empty())continue;
      ImageTypes types(path,module.getDataLayout());
      bool callbackExit=checkedCallbackFaultFunction(function);
      auto *fileExit=checkedFileFaultFunction(function) ? checkedFileFaultExit(function,types) : nullptr;
      if(checkedFileFaultFunction(function) && !fileExit)
        report_fatal_error("file fault exit requires the matching native file argument and revoke operation");
      auto *taskExit=checkedTaskFaultFunction(function) ? checkedTaskFaultExit(module,types) : nullptr;
      if(checkedTaskFaultFunction(function) && !taskExit)
        report_fatal_error("task fault exit requires the matching-image task revoke operation");
      auto *exception=!taskExit && !fileExit && !callbackExit && !callbacks.contains(&function) &&
          component_link::hasStockExceptionUnwinder(path) ?
          component_link::checkedExceptionExit(module,types,"checked-loop-backedges") : nullptr;
      unsigned abort=(taskExit || fileExit || callbackExit || exception) ? 0 : koperation_data::descriptorId(module,"ud2_terminal");
      auto ids=image.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_ud2_terminal");
      if(!taskExit && !fileExit && !callbackExit && !exception && (!module.getNamedMetadata("ebpfos.koperation.bindings") ||
          !abort || ids.size()!=1 || ids.front()!=abort))
        report_fatal_error("checked loop backedges require existing terminal UD2");
      IRBuilder<> builder(module.getContext());
      std::map<std::vector<unsigned>,BasicBlock *> failures;
      SmallVector<std::pair<BasicBlock *,BasicBlock *>,8> cleanup;
      for(auto [latch,header]:planned) {
        auto &failed=failures[iterators.cleanupKey(latch)];
        if(!failed) {
          failed=BasicBlock::Create(module.getContext(),"loop.exhausted",&function);
          cleanup.push_back({failed,latch});
        }
        auto *gate=SplitEdge(latch,header);
        if(!gate)report_fatal_error("cannot split checked loop backedge");
        gate->setName("loop.backedge");
        auto *normal=BasicBlock::Create(module.getContext(),"loop.continue",&function,header);
        builder.SetInsertPoint(normal);builder.CreateBr(header);
        header->replacePhiUsesWith(gate,normal);
        auto *old=gate->getTerminator();builder.SetInsertPoint(old);
        builder.SetCurrentDebugLocation(latch->getTerminator()->getDebugLoc());
        auto *type=FunctionType::get(builder.getVoidTy(),false);
        auto *operation=InlineAsm::get(type,assembly,"!i",true);
        builder.CreateCallBr(type,operation,normal,{failed});old->eraseFromParent();
        ++checked;
      }
      // Build every incoming escape edge first. Cleanup must see the actual
      // source scope at the failure, including all shared predecessors.
      for(auto [failed,latch]:cleanup) {
        builder.SetInsertPoint(failed);iterators.emitCleanup(builder,latch);
        if(taskExit || fileExit) {
          auto *revoked=fileExit ? builder.CreateCall(fileExit,{function.getArg(0)}) : builder.CreateCall(taskExit);
          auto *result=function.getReturnType();
          auto *status=builder.CreateSExtOrTrunc(revoked,result);
          builder.CreateRet(builder.CreateSelect(builder.CreateICmpEQ(revoked,builder.getInt32(0)),
              ConstantInt::get(result,uint64_t(int64_t(-40))),status));
        } else if(callbackExit) {
          builder.CreateRet(ConstantInt::get(function.getReturnType(),uint64_t(int64_t(-40))));
        } else if(exception) {
          component_link::closeCompilerRcuBeforeTerminal(builder);
          builder.CreateCall(exception,{builder.getInt64(uint64_t(int64_t(-40)))});
          auto *result=function.getReturnType();
          if(result->isVoidTy())builder.CreateRetVoid();
          else builder.CreateRet(result->isIntegerTy() ?
              ConstantInt::get(result,uint64_t(int64_t(-40))) : Constant::getNullValue(result));
        } else {
          asm_lifter::emitTerminalTrap(builder,abort);builder.CreateUnreachable();
        }
      }
      for(auto attribute:{Attribute::Memory,Attribute::NoSync,Attribute::NoFree,
                          Attribute::WillReturn,Attribute::MustProgress,
                          Attribute::NoUnwind,Attribute::Speculatable})
        function.removeFnAttr(attribute);
      functions.invalidate(function,PreservedAnalyses::none());
      failureFunctions.insert(&function);
      errs()<<"checked_loop_backedges "<<function.getName()<<" edges="<<planned.size()<<'\n';
    }
    component_link::invalidateFailureEffects(module,failureFunctions);
    unsigned imports=native_set::bindCompilerImports(module);
    errs()<<"compiler_kfunc_imports calls="<<imports<<'\n';
    errs()<<"checked_loop_backedges total="<<checked<<" source_proved="<<proved<<'\n';
    return checked || imports ? llvm::PreservedAnalyses::none() : llvm::PreservedAnalyses::all();
  }
};
} // namespace ebpfos
