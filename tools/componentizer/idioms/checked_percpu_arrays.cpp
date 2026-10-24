// SPDX-License-Identifier: GPL-2.0-only
// Keep the CPU template unchanged; select an existing instruction displacement.
#include "checked_compile_scope.h"
#include "../component_link/exception_paths.h"
#include "percpu_store_footprint.h"
#include "../plan/asm_terminal_trap.h"
#include "../plan/koperation_emitter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
namespace {
unsigned arrayCount(const ebpfos::BTF &image,unsigned id,unsigned offset,
                    unsigned bytes,unsigned depth=0) {
 if(depth>32)return 0;
 auto *type=image.type(image.strip(id));if(!type)return 0;
 if(btf_is_array(type)) {
  auto *array=btf_array(type);auto *element=image.type(image.strip(array->type));
  return !offset&&array->nelems&&array->nelems<=64&&element&&btf_is_int(element)&&
    element->size==bytes ? array->nelems:0;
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
struct CheckedPerCpuArrays:PassInfoMixin<CheckedPerCpuArrays> {
 PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
  const char *path=getenv("EBPFOS_TYPE_BTF");
  if(!path)report_fatal_error("checked per-CPU arrays require matching-image BTF");
  ebpfos::BTF image(path);auto area=ebpfos::cpuAreaView(image);
  struct Site {CallInst *call;GetElementPtrInst *gep;Value *index;unsigned count,bytes,payload;};
  SmallVector<Site,8> sites;
  for(auto &function:module)if(ebpfos::checkedCompileFunction(function))for(auto &instruction:instructions(function)) {
   auto *call=dyn_cast<CallInst>(&instruction);if(!call)continue;
   auto *record=ebpfos::existingKoperationMetadata(*call,"ebpfos.koperation.percpu-rmw");
   if(!area||!record||record->getNumOperands()!=2||call->arg_size()!=2||
      !StringRef(image.name(ebpfos::koperationFunction(*call))).starts_with("bpf_ebpfos_kop_percpu_area_")||
      !ebpfos::percpuStoreFootprint(instruction,image))continue;
   auto *width=mdconst::dyn_extract<ConstantInt>(record->getOperand(0));
   auto *payload=mdconst::dyn_extract<ConstantInt>(record->getOperand(1));
   auto *gep=dyn_cast<GetElementPtrInst>(call->getArgOperand(0));
   if(!width||!payload||!gep||!gep->hasOneUse()||gep->getNumIndices()!=1||
      !gep->getSourceElementType()->isIntegerTy(8)||gep->getAddressSpace()||
      module.getDataLayout().getIndexSizeInBits(0)!=64)continue;
   auto *root=dyn_cast<GlobalVariable>(gep->getPointerOperand());
   if(!root||root->getName()!="__percpu_area"||root->getSection()!=".ksyms"||
      !root->getMetadata("ebpfos.percpu.area.root"))continue;
   // This form has only the area-relative footprint. A separate symbolic
   // source-offset witness would need its own grounded relocation too.
   if(call->getMetadata("ebpfos.koperation.percpu-source"))continue;
   unsigned bytes=width->getZExtValue()/8;
   if(!bytes||!isPowerOf2_32(bytes))continue;
   auto *scale=dyn_cast<BinaryOperator>(gep->getOperand(1));
   if(!scale||scale->getOpcode()!=Instruction::Shl||!scale->getType()->isIntegerTy(64))continue;
   auto *shift=dyn_cast<ConstantInt>(scale->getOperand(1));
   if(!shift||shift->getZExtValue()!=Log2_32(bytes))continue;
   // With at most32 input bits and at most an eight-byte scalar, scaling
   // cannot wrap at the64-bit GEP index width. Wider modular indices stay out.
   auto *extend=dyn_cast<CastInst>(scale->getOperand(0));
   if(!extend||(extend->getOpcode()!=Instruction::SExt&&extend->getOpcode()!=Instruction::ZExt)||
      !extend->getSrcTy()->isIntegerTy()||extend->getSrcTy()->getIntegerBitWidth()>32)continue;
   if(llvm::any_of(call->users(),[](User *user){
      auto *extract=dyn_cast<ExtractValueInst>(user);
      return !extract||extract->getNumIndices()!=1||*extract->idx_begin()!=0;
   }))continue;
   unsigned count=arrayCount(image,area->type,payload->getZExtValue(),bytes);
   if(!count||uint64_t(payload->getZExtValue())+uint64_t(count-1)*bytes>0xffffff)continue;
   auto encoded=ebpfos::koperationPayload(*call);
   if(!encoded||(*encoded&0xffffff)!=payload->getZExtValue())continue;
   sites.push_back({call,gep,scale->getOperand(0),count,bytes,unsigned(payload->getZExtValue())});
  }
  auto callbacks=component_link::exceptionCallbackClosure(module);
  SmallPtrSet<Function *,8> changed;unsigned trap=0;json::Array records;
  for(auto site:sites) {
   auto *call=site.call;auto *function=call->getFunction();auto *result=function->getReturnType();
   bool integer=result->isIntegerTy()&&result->getIntegerBitWidth()>=32&&
      result->getIntegerBitWidth()<=64&&!callbacks.contains(function);
   if(!integer&&!trap) {
    trap=component_link::terminalTrapDescriptor(module,image);
    if(!trap)report_fatal_error("checked per-CPU arrays require the existing terminal instruction");
   }
   auto *before=call->getParent();auto *after=before->splitBasicBlock(call,"percpu.array.join");
   before->getTerminator()->eraseFromParent();
   auto *failure=BasicBlock::Create(module.getContext(),"percpu.array.outside",function,after);
   IRBuilder<> branch(before);branch.SetCurrentDebugLocation(call->getDebugLoc());
   auto *dispatch=branch.CreateSwitch(site.index,failure,site.count);
   auto *value=call->getType()->isVoidTy()?nullptr:
      PHINode::Create(call->getType(),site.count,"percpu.array.result",call);
   for(unsigned n=0;n<site.count;++n) {
    auto *arm=BasicBlock::Create(module.getContext(),"percpu.array.element",function,after);
    dispatch->addCase(ConstantInt::get(cast<IntegerType>(site.index->getType()),n),arm);
    IRBuilder<> body(arm);body.SetCurrentDebugLocation(call->getDebugLoc());
    auto *copy=cast<CallInst>(call->clone());
    uint64_t encoded=(*ebpfos::koperationPayload(*call)&~uint64_t(0xffffff))|
       uint64_t(site.payload+n*site.bytes);
    auto *generated=cast<ExtractValueInst>(koperation_data::emitKoperation(body,
       ebpfos::koperationFunction(*call),encoded,
       {site.gep->getPointerOperand(),call->getArgOperand(1)},64,true,0,false,true));
    auto *generatedCall=cast<CallInst>(generated->getAggregateOperand());
    auto *oldAsm=cast<InlineAsm>(call->getCalledOperand());
    auto *newAsm=cast<InlineAsm>(generatedCall->getCalledOperand());
    if(oldAsm->getFunctionType()!=newAsm->getFunctionType()||
       oldAsm->getConstraintString()!=newAsm->getConstraintString())
     report_fatal_error("per-CPU instruction emission changed its register ABI");
    copy->setCalledOperand(newAsm);copy->setArgOperand(0,site.gep->getPointerOperand());
    copy->setMetadata("ebpfos.koperation.payload",generatedCall->getMetadata("ebpfos.koperation.payload"));
    copy->addFnAttr(Attribute::get(module.getContext(),"ebpfos.koperation.payload",std::to_string(encoded)));
    copy->setMetadata("ebpfos.koperation.percpu-rmw",MDNode::get(module.getContext(),{
       ConstantAsMetadata::get(body.getInt32(site.bytes*8)),
       ConstantAsMetadata::get(body.getInt32(site.payload+n*site.bytes))}));
    generated->eraseFromParent();generatedCall->eraseFromParent();body.Insert(copy);
    if(value)value->addIncoming(copy,arm);body.CreateBr(after);
   }
   // Compute failure cleanup after both the default edge and normal arms
   // exist, including any source loop paths through the continuation.
   IRBuilder<> error(failure);error.SetCurrentDebugLocation(call->getDebugLoc());
   if(integer)error.CreateRet(ConstantInt::get(result,uint64_t(int64_t(-34))));
   else {asm_lifter::emitTerminalTrap(error,trap);error.CreateUnreachable();}
   if(value)call->replaceAllUsesWith(value);call->eraseFromParent();site.gep->eraseFromParent();
   records.push_back(json::Object{{"function",function->getName()},{"array_elements",int64_t(site.count)},
      {"bytes",int64_t(site.bytes)},{"payload",int64_t(site.payload)},
      {"failure",integer?"integer -ERANGE bits":"existing terminal instruction"}});
   changed.insert(function);
  }
  component_link::invalidateFailureEffects(module,changed);
  if(verifyModule(module,&errs()))report_fatal_error("invalid checked per-CPU array lowering");
  outs()<<json::Value(json::Object{{"checks",int64_t(sites.size())},{"sites",std::move(records)}})<<'\n';
  return changed.empty()?PreservedAnalyses::all():PreservedAnalyses::none();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo(){return{
 LLVM_PLUGIN_API_VERSION,"checked-percpu-arrays",LLVM_VERSION_STRING,[](PassBuilder &builder){
 builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &passes,ArrayRef<PassBuilder::PipelineElement>){
  if(name!="ebpfos-checked-percpu-arrays")return false;
  passes.addPass(CheckedPerCpuArrays());return true;});}};}
