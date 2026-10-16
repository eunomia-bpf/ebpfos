// SPDX-License-Identifier: GPL-2.0-only
// Prototype: bound an original per-CPU instruction's fixed scalar array.
#include "tools/componentizer/component_link/exception_paths.h"
#include "tools/componentizer/idioms/percpu_store_footprint.h"
#include "tools/componentizer/plan/asm_terminal_trap.h"
#include "tools/componentizer/plan/koperation_emitter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
namespace {
// Find the actual fixed array beginning at the instruction's payload. Do
// not follow a pointer member or assign an extent to pointed-to storage.
static unsigned arrayCount(const ebpfos::BTF &image,unsigned id,unsigned offset,
                           unsigned bytes,unsigned depth=0) {
 if(depth>32)return 0;
 auto *type=image.type(image.strip(id));if(!type)return 0;
 if(btf_is_array(type)) {
  auto *a=btf_array(type);auto *element=image.type(image.strip(a->type));
  return !offset&&a->nelems&&a->nelems<=64&&element&&btf_is_int(element)&&
    element->size==bytes ? a->nelems:0;
 }
 if(!btf_is_struct(type))return 0;
 for(unsigned n=0;n<btf_vlen(type);++n) {
  auto &member=btf_members(type)[n];auto bit=btf_member_bit_offset(type,n);
  auto size=btf__resolve_size(image.data,member.type);
  if(btf_member_bitfield_size(type,n)||bit%8||size<=0)continue;
  unsigned start=bit/8;
  if(offset>=start&&uint64_t(offset-start)<uint64_t(size))
   return arrayCount(image,member.type,offset-start,bytes,depth+1);
 }
 return 0;
}
struct Checks:PassInfoMixin<Checks> {
 PreservedAnalyses run(Module &m,ModuleAnalysisManager &) {
  const char *path=getenv("EBPFOS_TYPE_BTF");if(!path)report_fatal_error("matching image required");
  ebpfos::BTF image(path);auto area=ebpfos::cpuAreaView(image);
  const char *mode=getenv("PX2_PERCPU_CHECK_MODE");bool payloadMode=mode&&StringRef(mode)=="payload";
  bool select=mode&&(StringRef(mode)=="select"||payloadMode);
  if(!mode||(StringRef(mode)!="range"&&!select))report_fatal_error("range, select or payload mode required");
  struct Site{CallInst *call;GetElementPtrInst *gep;Value *index;unsigned count,bytes,payload;};
  SmallVector<Site,8> sites;
  for(auto &f:m)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i)) {
   auto *record=ebpfos::existingKoperationMetadata(*call,"ebpfos.koperation.percpu-rmw");
   if(!area||!record||record->getNumOperands()!=2||call->arg_size()!=2||
      !StringRef(image.name(ebpfos::koperationFunction(*call))).starts_with("bpf_ebpfos_kop_percpu_area_")||
      !ebpfos::percpuStoreFootprint(i,image))continue;
   auto *width=mdconst::dyn_extract<ConstantInt>(record->getOperand(0));
   auto *payload=mdconst::dyn_extract<ConstantInt>(record->getOperand(1));
   auto *gep=dyn_cast<GetElementPtrInst>(call->getArgOperand(0));
   if(!width||!payload||!gep||!gep->hasOneUse()||gep->getNumIndices()!=1||
      !gep->getSourceElementType()->isIntegerTy(8)||gep->getAddressSpace())continue;
   auto *root=dyn_cast<GlobalVariable>(gep->getPointerOperand());
   if(!root||root->getName()!="__percpu_area"||root->getSection()!=".ksyms"||
      !root->getMetadata("ebpfos.percpu.area.root"))continue;
   unsigned bytes=width->getZExtValue()/8;
   if(!bytes||!isPowerOf2_32(bytes))continue;
   auto *scale=dyn_cast<BinaryOperator>(gep->getOperand(1));
   if(!scale||scale->getOpcode()!=Instruction::Shl||!scale->getType()->isIntegerTy(64))continue;
   auto *shift=dyn_cast<ConstantInt>(scale->getOperand(1));
   if(!shift||shift->getZExtValue()!=Log2_32(bytes))continue;
   // In this small rule the source index is at most 32 bits, so scaling
   // cannot wrap at 64 bits. Do not confuse a modular byte offset with an
   // out-of-range logical index in a general 64-bit GEP.
   auto *extend=dyn_cast<CastInst>(scale->getOperand(0));
   if(!extend||(extend->getOpcode()!=Instruction::SExt&&extend->getOpcode()!=Instruction::ZExt)||
      !extend->getSrcTy()->isIntegerTy()||extend->getSrcTy()->getIntegerBitWidth()>32)continue;
   if(payloadMode&&llvm::any_of(call->users(),[](User *user){
      auto *extract=dyn_cast<ExtractValueInst>(user);
      return !extract||extract->getNumIndices()!=1||*extract->idx_begin()!=0;
   }))continue;
   unsigned count=arrayCount(image,area->type,payload->getZExtValue(),bytes);
   if(!count)continue;
   auto encoded=ebpfos::koperationPayload(*call);
   if(!encoded||(*encoded&0xffffff)!=payload->getZExtValue())continue;
   sites.push_back({call,gep,scale->getOperand(0),count,bytes,unsigned(payload->getZExtValue())});
  }
  auto callbacks=component_link::exceptionCallbackClosure(m);SmallPtrSet<Function *,8> changed;
  unsigned trap=0;json::Array records;
  for(auto site:sites) {
   auto *call=site.call;auto *f=call->getFunction();auto *result=f->getReturnType();
   bool integer=result->isIntegerTy()&&result->getIntegerBitWidth()>=32&&
     result->getIntegerBitWidth()<=64&&!callbacks.contains(f);
   if(!integer&&!trap){trap=component_link::terminalTrapDescriptor(m,image);if(!trap)report_fatal_error("existing terminal operation missing");}
   auto fail=[&](IRBuilder<> &b){
    if(integer)b.CreateRet(ConstantInt::get(result,uint64_t(int64_t(-34))));
    else {asm_lifter::emitTerminalTrap(b,trap);b.CreateUnreachable();}
   };
   if(!select) {
    IRBuilder<> b(call);b.SetCurrentDebugLocation(call->getDebugLoc());
    auto *outside=b.CreateICmpUGE(site.index,ConstantInt::get(site.index->getType(),site.count),"percpu.array.outside");
    auto *end=SplitBlockAndInsertIfThen(outside,call,true);IRBuilder<> failure(end);
    // emitTerminalTrap expects an existing unreachable and does not emit one.
    if(integer){failure.CreateRet(ConstantInt::get(result,uint64_t(int64_t(-34))));end->eraseFromParent();}
    else asm_lifter::emitTerminalTrap(failure,trap);
    site.gep->moveBefore(call);
   } else {
    auto *before=call->getParent();auto *after=before->splitBasicBlock(call,"percpu.array.join");
    before->getTerminator()->eraseFromParent();
    auto *failure=BasicBlock::Create(m.getContext(),"percpu.array.outside",f,after);IRBuilder<> error(failure);fail(error);
    IRBuilder<> b(before);auto *dispatch=b.CreateSwitch(site.index,failure,site.count);
    auto *value=call->getType()->isVoidTy()?nullptr:PHINode::Create(call->getType(),site.count,"percpu.array.result",call);
    for(unsigned n=0;n<site.count;++n) {
     auto *arm=BasicBlock::Create(m.getContext(),"percpu.array.element",f,after);
     dispatch->addCase(ConstantInt::get(cast<IntegerType>(site.index->getType()),n),arm);IRBuilder<> body(arm);
     auto *copy=cast<CallInst>(call->clone());
     if(payloadMode) {
      uint64_t encoded=(*ebpfos::koperationPayload(*call)&~uint64_t(0xffffff))|
         uint64_t(site.payload+n*site.bytes);
      // Generate the existing instruction form, then retain the original
      // call's result shape, attributes and other metadata. Never pass an
      // adjusted template to this_cpu_ptr, which requires its original root.
      auto *generated=cast<ExtractValueInst>(koperation_data::emitKoperation(body,
          ebpfos::koperationFunction(*call),encoded,
          {site.gep->getPointerOperand(),call->getArgOperand(1)},64,true,0,false,true));
      auto *generatedCall=cast<CallInst>(generated->getAggregateOperand());
      auto *oldAsm=cast<InlineAsm>(call->getCalledOperand());
      auto *newAsm=cast<InlineAsm>(generatedCall->getCalledOperand());
      if(oldAsm->getFunctionType()!=newAsm->getFunctionType()||oldAsm->getConstraintString()!=newAsm->getConstraintString())
       report_fatal_error("per-CPU instruction emission changed its register ABI");
      copy->setCalledOperand(newAsm);copy->setArgOperand(0,site.gep->getPointerOperand());
      copy->setMetadata("ebpfos.koperation.payload",generatedCall->getMetadata("ebpfos.koperation.payload"));
      copy->addFnAttr(Attribute::get(m.getContext(),"ebpfos.koperation.payload",std::to_string(encoded)));
      copy->setMetadata("ebpfos.koperation.percpu-rmw",MDNode::get(m.getContext(),{
         ConstantAsMetadata::get(body.getInt32(site.bytes*8)),
         ConstantAsMetadata::get(body.getInt32(site.payload+n*site.bytes))}));
      generated->eraseFromParent();generatedCall->eraseFromParent();
     } else {
      auto *fixed=cast<GetElementPtrInst>(site.gep->clone());fixed->setOperand(1,ConstantInt::get(Type::getInt64Ty(m.getContext()),n*site.bytes));body.Insert(fixed);
      copy->setArgOperand(0,fixed);
     }
     body.Insert(copy);
     if(value)value->addIncoming(copy,arm);body.CreateBr(after);
    }
    if(value)call->replaceAllUsesWith(value);call->eraseFromParent();site.gep->eraseFromParent();
   }
   records.push_back(json::Object{{"function",f->getName()},{"array_elements",int64_t(site.count)},
      {"bytes",int64_t(site.bytes)},{"payload",int64_t(site.payload)},
      {"mode",payloadMode?"constant instruction offsets":select?"constant addresses":"range predicate"},
      {"failure",integer?"integer -ERANGE bits":"existing terminal operation"}});changed.insert(f);
  }
  component_link::invalidateFailureEffects(m,changed);
  if(verifyModule(m,&errs()))report_fatal_error("invalid per-CPU array check");
  outs()<<json::Value(json::Object{{"checks",int64_t(sites.size())},{"sites",std::move(records)}})<<'\n';
  return changed.empty()?PreservedAnalyses::all():PreservedAnalyses::none();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo(){return{
 LLVM_PLUGIN_API_VERSION,"prototype-percpu-array-check",LLVM_VERSION_STRING,[](PassBuilder &b){
 b.registerPipelineParsingCallback([](StringRef n,ModulePassManager &p,ArrayRef<PassBuilder::PipelineElement>){
  if(n!="proto-percpu-array-check")return false;p.addPass(Checks());return true;});}};}
