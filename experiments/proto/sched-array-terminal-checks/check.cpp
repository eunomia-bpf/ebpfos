// SPDX-License-Identifier: GPL-2.0-only
// Prototype only: fixed-array checks for interfaces without an integer error.
#include "tools/componentizer/btf_image_types.h"
#include "tools/componentizer/component_link/exception_paths.h"
#include "tools/componentizer/plan/asm_terminal_trap.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/GetElementPtrTypeIterator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
namespace {
struct Checks : PassInfoMixin<Checks> {
 PreservedAnalyses run(Module &m,ModuleAnalysisManager &) {
  const char *path=getenv("EBPFOS_TYPE_BTF");
  if(!path)report_fatal_error("prototype requires matching-image BTF");
  ebpfos::BTF image(path);unsigned trap=0;
  auto callbacks=component_link::exceptionCallbackClosure(m);
  SmallPtrSet<Function *,16> exceptional;
  SmallVector<Instruction *,32> operations;
  for(auto &f:m)for(auto &i:instructions(f))
   if(isa<LoadInst>(i)||isa<StoreInst>(i))operations.push_back(&i);
  unsigned arrays=0,cases=0,unsupported=0;
  json::Array records;
  for(auto *operation:operations) {
   auto *load=dyn_cast<LoadInst>(operation);auto *store=dyn_cast<StoreInst>(operation);
   Value *address=load?load->getPointerOperand():store->getPointerOperand();
   auto *gep=dyn_cast<GetElementPtrInst>(address);
   if(!gep||isa<AllocaInst>(getUnderlyingObject(gep)))continue;
   if((load&&load->isAtomic())||(store&&store->isAtomic()))continue;
   // A single runtime index into an actual fixed IR array. The first GEP
   // index must be zero; it cannot establish an extent for an arbitrary ptr.
   unsigned ordinal=0,variable=0;uint64_t extent=0;Value *index=nullptr;
   bool valid=true;Type *container=nullptr;
   for(auto it=gep_type_begin(gep),end=gep_type_end(gep);it!=end;++it,++ordinal) {
    Value *v=it.getOperand();
    if(auto *constant=dyn_cast<ConstantInt>(v)) {
     if(ordinal==0&&!constant->isZero())valid=false;
     container=it.getIndexedType();
     continue;
    }
    ++variable;auto *array=dyn_cast_or_null<ArrayType>(container);
    if(!array||ordinal==0){valid=false;continue;}
    index=v;extent=array->getNumElements();container=it.getIndexedType();
   }
   if(!valid||variable!=1||!extent)continue;
   auto *function=operation->getFunction();
   auto *result=function->getReturnType();
   // Leave the earlier integer-error rule to its own pass. This rule is
   // only for interfaces it cannot encode, including callback closures.
   bool integerError=result->isIntegerTy()&&result->getIntegerBitWidth()>=32&&
     result->getIntegerBitWidth()<=64&&!callbacks.contains(function);
   if(integerError)continue;
   if(extent>64||index->getType()->getIntegerBitWidth()<7||
      !(result->isVoidTy()||result->isPointerTy()||result->isIntegerTy())){
    ++unsupported;continue;
   }
   if(!trap){trap=component_link::terminalTrapDescriptor(m,image);
    if(!trap)report_fatal_error("fixed-array check requires existing terminal operation");}
   auto *before=operation->getParent();
   auto *after=before->splitBasicBlock(operation,"array.checked.join");
   before->getTerminator()->eraseFromParent();
   auto *failure=BasicBlock::Create(m.getContext(),"array.out.of.bounds",function,after);
   IRBuilder<> fail(failure);asm_lifter::emitTerminalTrap(fail,trap);fail.CreateUnreachable();
   IRBuilder<> builder(before);auto *dispatch=builder.CreateSwitch(index,failure,extent);
   PHINode *value=load?PHINode::Create(load->getType(),extent,"array.checked.value",operation):nullptr;
   unsigned selected=0;
   for(auto it=gep->idx_begin();it!=gep->idx_end();++it,++selected)if(it->get()==index)break;
   for(uint64_t n=0;n<extent;++n) {
    auto *block=BasicBlock::Create(m.getContext(),"array.in.bounds",function,after);
    auto *constant=ConstantInt::get(cast<IntegerType>(index->getType()),n);
    dispatch->addCase(constant,block);IRBuilder<> arm(block);
    auto *fixed=cast<GetElementPtrInst>(gep->clone());fixed->setOperand(selected+1,constant);
    arm.Insert(fixed,"array.fixed.address");
    auto *copy=operation->clone();copy->setOperand(load?0:1,fixed);arm.Insert(copy);
    if(value)value->addIncoming(copy,block);
    arm.CreateBr(after);
   }
   if(value)load->replaceAllUsesWith(value);
   records.push_back(json::Object{{"function",function->getName()},
      {"array_elements",int64_t(extent)},{"store",bool(store)},{"pointer_result",result->isPointerTy()},
      {"result_bits",int64_t(result->isIntegerTy()?result->getIntegerBitWidth():0)}});
   operation->eraseFromParent();if(gep->use_empty())gep->eraseFromParent();
   exceptional.insert(function);++arrays;cases+=extent;
  }
  component_link::invalidateFailureEffects(m,exceptional);
  if(verifyModule(m,&errs()))report_fatal_error("invalid prototype array check");
  outs()<<json::Value(json::Object{{"checked_arrays",arrays},{"constant_cases",cases},
    {"unsupported_arrays",unsupported},{"accesses",std::move(records)}})<<'\n';
  return arrays?PreservedAnalyses::none():PreservedAnalyses::all();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo(){
 return {LLVM_PLUGIN_API_VERSION,"prototype-terminal-array-checks",LLVM_VERSION_STRING,
 [](PassBuilder &b){b.registerPipelineParsingCallback([](StringRef n,ModulePassManager &p,
 ArrayRef<PassBuilder::PipelineElement>){if(n!="proto-terminal-array-checks")return false;
 p.addPass(Checks());return true;});}};
}
