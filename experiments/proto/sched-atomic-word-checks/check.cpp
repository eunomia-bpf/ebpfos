// SPDX-License-Identifier: GPL-2.0-only
// Check a word address at an atomic/lowered-instruction consumer.
#include "tools/componentizer/component_link/exception_paths.h"
#include "tools/componentizer/plan/asm_terminal_trap.h"
#include "tools/componentizer/plan/koperation_result.h"
#include "llvm/Analysis/ValueTracking.h"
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
  struct Site{Instruction *use;GetElementPtrInst *gep;GlobalVariable *global;unsigned operand;};
  SmallVector<Site,8> sites;auto &layout=m.getDataLayout();
  for(auto &f:m)for(auto &i:instructions(f))if(auto *gep=dyn_cast<GetElementPtrInst>(&i)){
   if(gep->getNumIndices()!=1||!gep->getSourceElementType()->isIntegerTy(64)||
      isa<ConstantInt>(gep->getOperand(1))||gep->getAddressSpace())continue;
   int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(gep->getPointerOperand(),offset,layout);
   auto *global=dyn_cast<GlobalVariable>(base->stripPointerCastsAndAliases());
   if(!global||global->getSection()!=".ksyms"||offset||!global->getValueType()->isSized()||
      layout.getTypeAllocSize(global->getValueType())!=TypeSize::getFixed(8))continue;
   SmallVector<Site,8> local;bool valid=!gep->use_empty();
   for(Use &u:gep->uses()){
    auto *i=dyn_cast<Instruction>(u.getUser());unsigned operand=u.getOperandNo();bool access=false;
    if(auto *rmw=dyn_cast_or_null<AtomicRMWInst>(i))access=operand==0&&rmw->getValOperand()->getType()->isIntegerTy(64);
    if(auto *cmp=dyn_cast_or_null<AtomicCmpXchgInst>(i))access=operand==0&&cmp->getCompareOperand()->getType()->isIntegerTy(64);
    if(auto *call=dyn_cast_or_null<CallInst>(i)){
     auto footprint=ebpfos::koperationMemoryAccess(*call,u);
     access=footprint&&footprint->bytes==8&&footprint->writes;
    }
    valid&=access;if(access)local.push_back({i,gep,global,operand});
   }
   if(valid)sites.append(local);
  }
  unsigned trap=0;SmallPtrSet<Function *,8> changed;json::Array records;auto callbacks=component_link::exceptionCallbackClosure(m);
  for(auto site:sites){auto *use=site.use;auto *index=site.gep->getOperand(1);
   auto *result=use->getFunction()->getReturnType();bool integer=result->isIntegerTy()&&result->getIntegerBitWidth()>=32&&result->getIntegerBitWidth()<=64&&!callbacks.contains(use->getFunction());
   if(!integer&&!trap){const char *path=getenv("EBPFOS_TYPE_BTF");if(!path)report_fatal_error("atomic word check needs actual image");
    ebpfos::BTF image(path);trap=component_link::terminalTrapDescriptor(m,image);if(!trap)report_fatal_error("atomic word check needs existing terminal operation");}
   IRBuilder<> before(use);before.SetCurrentDebugLocation(use->getDebugLoc());
   auto *outside=before.CreateICmpNE(index,ConstantInt::get(index->getType(),0),"atomic.word.outside");
   auto *end=SplitBlockAndInsertIfThen(outside,use,true);IRBuilder<> failure(end);
   if(integer){failure.CreateRet(ConstantInt::get(result,uint64_t(int64_t(-34))));end->eraseFromParent();}
   else asm_lifter::emitTerminalTrap(failure,trap);
   auto *fixed=cast<GetElementPtrInst>(site.gep->clone());fixed->setOperand(1,ConstantInt::get(index->getType(),0));
   IRBuilder<> normal(use);normal.Insert(fixed,"atomic.word.address");use->setOperand(site.operand,fixed);
   records.push_back(json::Object{{"function",use->getFunction()->getName()},{"global",site.global->getName()},
    {"line",int64_t(use->getDebugLoc()?use->getDebugLoc().getLine():0)},{"operand",int64_t(site.operand)},{"failure",integer?"integer -ERANGE bits":"existing terminal operation"},
    {"operation",isa<CallInst>(use)?"original lowered memory instruction":"original LLVM atomic"}});
   changed.insert(use->getFunction());if(site.gep->use_empty())site.gep->eraseFromParent();
  }
  component_link::invalidateFailureEffects(m,changed);if(verifyModule(m,&errs()))report_fatal_error("invalid atomic word check");
  outs()<<json::Value(json::Object{{"checks",int64_t(sites.size())},{"sites",std::move(records)}})<<'\n';
  return changed.empty()?PreservedAnalyses::all():PreservedAnalyses::none();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo(){return{
 LLVM_PLUGIN_API_VERSION,"prototype-atomic-word-check",LLVM_VERSION_STRING,[](PassBuilder &b){
 b.registerPipelineParsingCallback([](StringRef n,ModulePassManager &p,ArrayRef<PassBuilder::PipelineElement>){
  if(n!="proto-atomic-word-check")return false;p.addPass(Check());return true;});}};}
