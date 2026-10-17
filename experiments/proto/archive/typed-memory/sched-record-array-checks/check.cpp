// SPDX-License-Identifier: GPL-2.0-only
// Prototype: check actual memory uses of fixed arrays, including lifted atomics.
#include "tools/componentizer/component_link/exception_paths.h"
#include "tools/componentizer/plan/asm_terminal_trap.h"
#include "tools/componentizer/plan/koperation_result.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/GetElementPtrTypeIterator.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
namespace {
bool scalarWord(Type *type,const DataLayout &layout,unsigned depth=0) {
 if(depth>16||!type->isSized()||layout.getTypeAllocSize(type)!=8)return false;
 if(type->isIntegerTy(64))return true;
 if(auto *array=dyn_cast<ArrayType>(type))return array->getNumElements()==1&&scalarWord(array->getElementType(),layout,depth+1);
 if(auto *record=dyn_cast<StructType>(type))return !record->isOpaque()&&record->getNumElements()==1&&
   (!record->hasName()||!record->getName().starts_with("union."))&&
   layout.getStructLayout(record)->getElementOffset(0)==0&&scalarWord(record->getElementType(0),layout,depth+1);
 return false;
}
struct Checks:PassInfoMixin<Checks> {
 PreservedAnalyses run(Module &m,ModuleAnalysisManager &) {
  const char *path=getenv("EBPFOS_TYPE_BTF");if(!path)report_fatal_error("matching image required");
  ebpfos::BTF image(path);const auto &layout=m.getDataLayout();
  struct Site{Instruction *use;GetElementPtrInst *array,*word;Value *index;unsigned operand,selected,count,bytes;StringRef operation;};
  SmallVector<Site,16> sites;
  for(auto &f:m)for(auto &i:instructions(f))for(Use &u:i.operands()) {
   if(!u->getType()->isPointerTy())continue;
   unsigned operand=u.getOperandNo(),bytes=0;StringRef operation;
   if(auto *load=dyn_cast<LoadInst>(&i);load&&operand==0&&load->getType()->isSized()) {bytes=layout.getTypeStoreSize(load->getType());operation="load";}
   if(auto *store=dyn_cast<StoreInst>(&i);store&&operand==1&&store->getValueOperand()->getType()->isSized()) {bytes=layout.getTypeStoreSize(store->getValueOperand()->getType());operation="store";}
   if(auto *rmw=dyn_cast<AtomicRMWInst>(&i);rmw&&operand==0){bytes=layout.getTypeStoreSize(rmw->getValOperand()->getType());operation="atomicrmw";}
   if(auto *cmp=dyn_cast<AtomicCmpXchgInst>(&i);cmp&&operand==0){bytes=layout.getTypeStoreSize(cmp->getCompareOperand()->getType());operation="cmpxchg";}
   if(auto *call=dyn_cast<CallInst>(&i))if(auto footprint=ebpfos::koperationMemoryAccess(*call,u)){bytes=footprint->bytes;operation="lowered memory instruction";}
   if(!bytes||operation.empty())continue;
   auto *array=dyn_cast<GetElementPtrInst>(u.get());GetElementPtrInst *word=nullptr;
   if(!array||array->getAddressSpace()||isa<AllocaInst>(getUnderlyingObject(array)))continue;
   if(array->getNumIndices()==1&&array->getSourceElementType()->isIntegerTy(64)&&
      array->getOperand(1)->getType()->isIntegerTy(64)&&!isa<ConstantInt>(array->getOperand(1))) {
    word=array;array=dyn_cast<GetElementPtrInst>(word->getPointerOperand());
    if(!array||array->getAddressSpace()||bytes!=8||!scalarWord(array->getResultElementType(),layout))continue;
   }
   unsigned ordinal=0,variable=0,selected=0;uint64_t count=0;Value *index=nullptr;Type *container=nullptr;bool valid=true;
   for(auto it=gep_type_begin(array),end=gep_type_end(array);it!=end;++it,++ordinal) {
    Value *value=it.getOperand();
    if(auto *constant=dyn_cast<ConstantInt>(value)) {
     if(!ordinal&&!constant->isZero())valid=false;
    }else {
     ++variable;auto *bound=dyn_cast_or_null<ArrayType>(container);
     if(!ordinal||!bound){valid=false;break;}
     count=bound->getNumElements();index=value;selected=ordinal+1;
    }
    container=it.getIndexedType();
   }
   if(!valid||variable!=1||!count||count>128||!index->getType()->isIntegerTy()||
      index->getType()->getIntegerBitWidth()<Log2_64_Ceil(count+1)||
      !array->getResultElementType()->isSized()||layout.getTypeAllocSize(array->getResultElementType())<bytes)continue;
   // Keep already measured small ordinary loads/stores with the earlier
   // selector. This question adds lowered/atomic uses and larger arrays.
   if(count<=64&&!word&&(operation=="load"||operation=="store"))continue;
   // Used aggregate outputs require a separate scalar-result lowering.
   // Do not invent one in this address-selection question.
   if(!i.use_empty()&&!i.getType()->isSingleValueType())continue;
   sites.push_back({&i,array,word,index,operand,selected,unsigned(count),bytes,operation});
  }
  DenseMap<Instruction *,unsigned> multiplicity;for(auto site:sites)++multiplicity[site.use];
  llvm::erase_if(sites,[&](const Site &site){return multiplicity[site.use]!=1;});
  auto callbacks=component_link::exceptionCallbackClosure(m);SmallPtrSet<Function *,8> changed;unsigned trap=0;json::Array records;
  for(auto site:sites) {
   auto *use=site.use;auto *f=use->getFunction();auto *result=f->getReturnType();
   bool integer=result->isIntegerTy()&&result->getIntegerBitWidth()>=32&&result->getIntegerBitWidth()<=64&&!callbacks.contains(f);
   if(!integer&&!trap){trap=component_link::terminalTrapDescriptor(m,image);if(!trap)report_fatal_error("existing terminal operation required");}
   auto *before=use->getParent();auto *after=before->splitBasicBlock(use,"record.array.join");before->getTerminator()->eraseFromParent();
   auto *failure=BasicBlock::Create(m.getContext(),"record.array.outside",f,after);IRBuilder<> fail(failure);
   if(integer)fail.CreateRet(ConstantInt::get(result,uint64_t(int64_t(-34))));else{asm_lifter::emitTerminalTrap(fail,trap);fail.CreateUnreachable();}
   IRBuilder<> b(before);BasicBlock *dispatchBlock=before;
   if(site.word) {
    dispatchBlock=BasicBlock::Create(m.getContext(),"record.array.word.valid",f,after);
    auto *outside=b.CreateICmpNE(site.word->getOperand(1),b.getInt64(0),"record.array.word.outside");
    b.CreateCondBr(outside,failure,dispatchBlock);b.SetInsertPoint(dispatchBlock);
   }
   auto *dispatch=b.CreateSwitch(site.index,failure,site.count);
   PHINode *value=use->use_empty()?nullptr:PHINode::Create(use->getType(),site.count,"record.array.value",use);
   for(unsigned n=0;n<site.count;++n) {
    auto *block=BasicBlock::Create(m.getContext(),"record.array.valid",f,after);IRBuilder<> arm(block);
    dispatch->addCase(ConstantInt::get(cast<IntegerType>(site.index->getType()),n),block);
    auto *fixed=cast<GetElementPtrInst>(site.array->clone());fixed->setOperand(site.selected,ConstantInt::get(site.index->getType(),n));arm.Insert(fixed);
    Value *address=fixed;
    if(site.word){auto *word=cast<GetElementPtrInst>(site.word->clone());word->setOperand(0,fixed);word->setOperand(1,arm.getInt64(0));arm.Insert(word);address=word;}
    auto *copy=use->clone();copy->setOperand(site.operand,address);arm.Insert(copy);if(value)value->addIncoming(copy,block);arm.CreateBr(after);
   }
   if(value)use->replaceAllUsesWith(value);
   records.push_back(json::Object{{"function",f->getName()},{"array_elements",site.count},{"cases",site.count},
     {"word_guard",bool(site.word)},{"bytes",site.bytes},{"operation",site.operation},
     {"failure",integer?"integer -ERANGE bits":"existing terminal operation"}});
   use->eraseFromParent();
   // Earlier sites may share address nodes. Leave dead address cleanup until
   // every recorded use is rewritten, so later sites keep valid references.
   changed.insert(f);
  }
  for(auto *f:changed)for(auto &block:*f) {
   bool again=true;
   while(again){again=false;for(auto it=block.begin();it!=block.end();) {
    Instruction *i=&*it++;if(isInstructionTriviallyDead(i)&&!isa<DbgInfoIntrinsic>(i)){i->eraseFromParent();again=true;}
   }}
  }
  component_link::invalidateFailureEffects(m,changed);
  if(verifyModule(m,&errs()))report_fatal_error("invalid record-array check");
  outs()<<json::Value(json::Object{{"checks",int64_t(sites.size())},{"sites",std::move(records)}})<<'\n';
  return sites.empty()?PreservedAnalyses::all():PreservedAnalyses::none();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo(){return{
 LLVM_PLUGIN_API_VERSION,"prototype-record-array-checks",LLVM_VERSION_STRING,[](PassBuilder &builder){
 builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &manager,ArrayRef<PassBuilder::PipelineElement>){
  if(name!="proto-record-array-checks")return false;manager.addPass(Checks());return true;});}};}
