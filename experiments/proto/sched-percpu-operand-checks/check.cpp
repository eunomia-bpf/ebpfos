// SPDX-License-Identifier: GPL-2.0-only
// Check the address operand consumed by an existing lowered per-CPU RMW.
#include "tools/componentizer/component_link/exception_paths.h"
#include "tools/componentizer/idioms/percpu_store_footprint.h"
#include "tools/componentizer/plan/asm_terminal_trap.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
namespace {
struct Check:PassInfoMixin<Check>{
 PreservedAnalyses run(Module &m,ModuleAnalysisManager &){
  const char *path=getenv("EBPFOS_TYPE_BTF");if(!path)report_fatal_error("operand checks need matching image");
  ebpfos::BTF image(path);SmallVector<CallInst *,16> calls;
  for(auto &f:m)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i))
   if(ebpfos::existingKoperationMetadata(*call,"ebpfos.koperation.percpu-rmw")&&call->arg_size()==2&&
      call->getArgOperand(0)->getType()->isPointerTy()&&
      isa<LoadInst>(call->getArgOperand(0))&&ebpfos::percpuStoreFootprint(i,image))calls.push_back(call);
  DenseMap<Function *,std::unique_ptr<DominatorTree>> trees;
  DenseMap<Value *,SmallVector<BasicBlock *,2>> checked;
  SmallPtrSet<Function *,16> changed;json::Array records;unsigned trap=0;
  for(auto *call:calls){auto *pointer=call->getArgOperand(0);auto *f=call->getFunction();
   auto &tree=trees[f];if(!tree)tree=std::make_unique<DominatorTree>(*f);
   bool known=false;for(auto *normal:checked[pointer])known|=tree->dominates(normal,call->getParent());
   if(known)continue;
   if(!trap){trap=component_link::terminalTrapDescriptor(m,image);if(!trap)report_fatal_error("operand check lacks existing terminal operation");}
   // Keep BTF pointee/per-CPU tags and source field declarations. A possible
   // LLVM optimization-only nonnull promise is not the verifier's contract.
   cast<LoadInst>(pointer)->setMetadata(LLVMContext::MD_nonnull,nullptr);
   IRBuilder<> before(call);before.SetCurrentDebugLocation(call->getDebugLoc());
   auto *condition=before.CreateICmpEQ(pointer,ConstantPointerNull::get(cast<PointerType>(pointer->getType())),"percpu.operand.null");
   auto *end=SplitBlockAndInsertIfThen(condition,call,true);IRBuilder<> failure(end);asm_lifter::emitTerminalTrap(failure,trap);
   checked[pointer].push_back(call->getParent());tree->recalculate(*f);changed.insert(f);
   records.push_back(json::Object{{"function",f->getName()},{"line",int64_t(call->getDebugLoc()?call->getDebugLoc().getLine():0)},
      {"address_operand",0},{"operation",image.name(ebpfos::koperationFunction(*call))}});
  }
  component_link::invalidateFailureEffects(m,changed);
  if(verifyModule(m,&errs()))report_fatal_error("invalid per-CPU operand check");
  outs()<<json::Value(json::Object{{"operand_checks",int64_t(records.size())},{"sites",std::move(records)}})<<'\n';
  return changed.empty()?PreservedAnalyses::all():PreservedAnalyses::none();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo(){return{
 LLVM_PLUGIN_API_VERSION,"prototype-percpu-operand-check",LLVM_VERSION_STRING,[](PassBuilder &b){
 b.registerPipelineParsingCallback([](StringRef n,ModulePassManager &p,ArrayRef<PassBuilder::PipelineElement>){
  if(n!="proto-percpu-operand-check")return false;p.addPass(Check());return true;});}};}
