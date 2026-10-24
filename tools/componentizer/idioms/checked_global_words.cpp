// SPDX-License-Identifier: GPL-2.0-only
// Check a complete word access into an existing eight-byte scalar allocation.
#include "checked_compile_scope.h"
#include "../component_link/exception_paths.h"
#include "../plan/asm_terminal_trap.h"
#include "checked_typed_words.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
namespace {
struct CheckedGlobalWords:PassInfoMixin<CheckedGlobalWords>{
 PreservedAnalyses run(Module &m,ModuleAnalysisManager &){
  struct Site{Instruction *access;GetElementPtrInst *gep;GlobalVariable *global;};
  SmallVector<Site,16> sites;
  auto &layout=m.getDataLayout();
  for(auto &f:m)if(ebpfos::checkedCompileFunction(f))for(auto &i:instructions(f))if(auto *gep=dyn_cast<GetElementPtrInst>(&i)){
   if(gep->getNumIndices()!=1||!gep->getType()->isPointerTy()||
      !gep->getOperand(1)->getType()->isIntegerTy()||!gep->getSourceElementType()->isIntegerTy(64)||
      isa<ConstantInt>(gep->getOperand(1))||gep->getAddressSpace())continue;
   if(layout.getIndexSizeInBits(gep->getAddressSpace())<=3)continue;
   if(layout.getTypeAllocSize(gep->getSourceElementType())!=TypeSize::getFixed(8))continue;
   int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(gep->getPointerOperand(),offset,layout);
   auto *global=dyn_cast<GlobalVariable>(base->stripPointerCastsAndAliases());
   // A defined private scalar has its own exact allocation, just like a
   // native word already bound through .ksyms. Declarations, aliases to
   // external storage, pointer cells and externally initialized data cannot
   // acquire a bound from this rule.
   bool privateWord=global && global->hasLocalLinkage() && global->hasInitializer() &&
      global->getValueType()->isIntegerTy(64) && !global->isExternallyInitialized() &&
      !global->isThreadLocal() && !global->getAddressSpace();
   if(!global||(global->getSection()!=".ksyms"&&!privateWord)||offset||!global->getValueType()->isSized()||
      layout.getTypeAllocSize(global->getValueType())!=TypeSize::getFixed(8))continue;
   bool valid=!gep->use_empty();
   for(auto *user:gep->users()){
    auto *load=dyn_cast<LoadInst>(user);auto *store=dyn_cast<StoreInst>(user);
    valid &= (load&&load->getPointerOperand()==gep&&load->getType()->isIntegerTy(64)&&!load->isAtomic())||
      (store&&store->getPointerOperand()==gep&&store->getValueOperand()->getType()->isIntegerTy(64)&&!store->isAtomic());
   }
   if(valid)for(auto *user:gep->users())sites.push_back({cast<Instruction>(user),gep,global});
  }
  auto callbacks=component_link::exceptionCallbackClosure(m);
  SmallPtrSet<Function *,16> changed;json::Array records;
  unsigned trap=0;
  for(auto site:sites){
   auto *use=site.access;auto *function=use->getFunction();auto *index=site.gep->getOperand(1);
   auto *result=function->getReturnType();bool integer=result->isIntegerTy()&&
      result->getIntegerBitWidth()>=32&&result->getIntegerBitWidth()<=64&&!callbacks.contains(function);
   if(!integer&&!trap){const char *path=getenv("EBPFOS_TYPE_BTF");
    if(!path)report_fatal_error("word guard requires actual image bindings");
    ebpfos::BTF image(path);trap=component_link::terminalTrapDescriptor(m,image);
    if(!trap)report_fatal_error("word guard requires existing terminal operation");
   }
   // Check at the actual access, not at a potentially speculated GEP. Once
   // every memory use is replaced, its old variable address disappears.
   IRBuilder<> before(use);before.SetCurrentDebugLocation(use->getDebugLoc());
   // GEP arithmetic is modular in the pointer's index width. A stride-eight
   // index such as 2^61 can still name byte zero in a 64-bit address space.
   // Check the effective displacement, preserving those defined addresses.
   unsigned bits=layout.getIndexSizeInBits(site.gep->getAddressSpace())-3;
   if(index->getType()->getIntegerBitWidth()>bits)
    index=before.CreateTrunc(index,IntegerType::get(m.getContext(),bits),"global.word.index");
   auto *condition=before.CreateICmpNE(index,ConstantInt::get(index->getType(),0),"global.word.outside");
   auto *end=SplitBlockAndInsertIfThen(condition,use,true);
   IRBuilder<> failure(end);
   if(integer){failure.CreateRet(ConstantInt::get(result,uint64_t(int64_t(-34))));end->eraseFromParent();}
   else asm_lifter::emitTerminalTrap(failure,trap);
   IRBuilder<> normal(use);auto *fixed=cast<GetElementPtrInst>(site.gep->clone());
   fixed->setOperand(1,ConstantInt::get(index->getType(),0));normal.Insert(fixed,"global.word.address");
   if(auto *load=dyn_cast<LoadInst>(use))load->setOperand(0,fixed);else cast<StoreInst>(use)->setOperand(1,fixed);
   records.push_back(json::Object{{"function",function->getName()},{"global",site.global->getName()},
      {"line",int64_t(use->getDebugLoc()?use->getDebugLoc().getLine():0)},
      {"failure",integer?"integer -ERANGE bits":"existing terminal operation"}});
   if(site.gep->use_empty())site.gep->eraseFromParent();changed.insert(function);
  }
  unsigned typed=0;
  if(const char *path=getenv("EBPFOS_TYPE_BTF")) {
   ebpfos::BTF image(path);
   typed=ebpfos::lowerCheckedTypedWords(m,image,records,changed);
  }
  component_link::invalidateFailureEffects(m,changed);
  if(verifyModule(m,&errs()))report_fatal_error("invalid global word guard");
  outs()<<json::Value(json::Object{{"word_checks",int64_t(sites.size())},{"typed_word_checks",typed},{"sites",std::move(records)}})<<'\n';
  return sites.empty() && !typed?PreservedAnalyses::all():PreservedAnalyses::none();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo(){return{
 LLVM_PLUGIN_API_VERSION,"ebpfos-checked-global-words",LLVM_VERSION_STRING,[](PassBuilder &b){
 b.registerPipelineParsingCallback([](StringRef name,ModulePassManager &p,ArrayRef<PassBuilder::PipelineElement>){
  if(name!="ebpfos-checked-global-words")return false;p.addPass(CheckedGlobalWords());return true;});}};}
