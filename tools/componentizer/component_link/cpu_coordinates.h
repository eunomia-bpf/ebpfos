// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../idioms/percpu_area_types.h"
#include "../idioms/percpu_address.h"
#include "../plan/koperation_emitter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Analysis/ConstantFolding.h"

namespace ebpfos::component_link {
// The existing image-link descriptor field handling, shared by census.
template<class Error>
inline uint64_t bindCpuPayload(uint64_t data,unsigned offsetBits,
                               uint64_t displacement,Error error) {
 uint64_t mask=(uint64_t(1)<<offsetBits)-1;
 if (displacement>mask)error("target CPU displacement exceeds descriptor format");
 return (data&~mask)|(displacement&mask);
}

// A shared this_cpu_off read can feed both an indexed template address
// and a dynamically loaded per-CPU pointer. Capture the instance once at
// the original read, even if the index becomes available after a call.
inline bool selectIndexedCpuObjects(llvm::CallInst &read,llvm::GlobalVariable &root,
                                    unsigned id,unsigned offset) {
 using namespace llvm;
 auto &layout=read.getModule()->getDataLayout();
 uint64_t payload=(uint64_t(id)<<24)|offset;
 if (!id || offset>0xffffff || read.arg_size()!=1 || read.getArgOperand(0)!=&root ||
     !read.getType()->isIntegerTy(64) || root.getAddressSpace() ||
     layout.getIndexSizeInBits(0)!=64 || layout.getPointerSizeInBits(0)!=64 ||
     layout.isNonIntegralPointerType(root.getType()) ||
     koperationFunction(read)!=id || koperationPayload(read)!=payload ||
     cast<InlineAsm>(read.getCalledOperand())->getAsmString()!=
         koperation_data::koperationAssembly(id,payload,1))return false;
 struct UseSite { IntToPtrInst *address; BinaryOperator *sum;
                  GetElementPtrInst *field; int64_t base;
                  SelectInst *choice=nullptr; int64_t other=0; };
 auto fixedOffset=[&](Value *value,int64_t &base) {
  auto *bits=dyn_cast<PtrToIntOperator>(value);
  return bits && !bits->getPointerAddressSpace() &&
      GetPointerBaseWithConstantOffset(bits->getPointerOperand(),base,layout)==&root;
 };
 SmallVector<UseSite,4> sites;
 for (auto *user:read.users()) {
  auto *sum=dyn_cast<BinaryOperator>(user);
  if (!sum || sum->getOpcode()!=Instruction::Add || !sum->hasOneUse())continue;
  auto *address=dyn_cast<IntToPtrInst>(*sum->user_begin());
  if (!address || address->getAddressSpace())continue;
  auto *value=sum->getOperand(sum->getOperand(0)==&read ? 1:0);
  int64_t base,other;
  if (auto *choice=dyn_cast<SelectInst>(value)) {
   // Both alternatives must be offsets in this same template. Keep the
   // source condition and move only the common base outside the choice.
   if (choice->hasOneUse() && fixedOffset(choice->getTrueValue(),base) &&
       fixedOffset(choice->getFalseValue(),other))
    sites.push_back({address,sum,nullptr,base,choice,other});
   continue;
  }
  if (fixedOffset(value,base)) {
   sites.push_back({address,sum,nullptr,base});
   continue;
  }
  auto *bits=dyn_cast<PtrToIntInst>(value);
  auto *field=bits ? dyn_cast<GetElementPtrInst>(bits->getPointerOperand()):nullptr;
  if (!field || field->getAddressSpace() ||
      field->hasAllConstantIndices() ||
      GetPointerBaseWithConstantOffset(field->getPointerOperand(),base,layout)!=&root)continue;
  sites.push_back({address,sum,field,base});
 }
 if (sites.empty())return false;
 IRBuilder<> capture(&read);
 auto *helper=ConstantExpr::getIntToPtr(capture.getInt64(154),capture.getPtrTy());
 auto *type=FunctionType::get(capture.getPtrTy(),{capture.getPtrTy()},false);
 auto *cpu=capture.CreateCall(type,helper,{&root},"selected.cpu");
 for (auto [address,sum,field,base,choice,other]:sites) {
  IRBuilder<> at(address);
  Value *displacement=at.getInt64(base);
  if (choice)
   displacement=at.CreateSelect(choice->getCondition(),displacement,at.getInt64(other));
  auto *selected=at.CreateGEP(at.getInt8Ty(),cpu,displacement);
  if (field) {
   SmallVector<Value *,4> indices(field->idx_begin(),field->idx_end());
   selected=at.CreateGEP(field->getSourceElementType(),selected,indices,"selected.field");
  }
  address->replaceAllUsesWith(selected);
  address->eraseFromParent();
  sum->eraseFromParent();
  if (choice)choice->eraseFromParent();
 }
 if (!read.use_empty()) {
  auto *slot=capture.CreateGEP(capture.getInt8Ty(),cpu,capture.getInt64(offset));
  read.replaceAllUsesWith(capture.CreateAlignedLoad(read.getType(),slot,Align(1),true));
 }
 read.eraseFromParent();
 return true;
}

// Bind the retained source coordinate once, before source-unit code generation
// or census packages roots/providers. A coordinate is only a linker fact: all
// existing storage, verifier and machine-effect rules retain their own jobs.
inline bool bindCpuCoordinates(llvm::Module &module, const BTF &image) {
 using namespace llvm;
 auto area=cpuAreaView(image);
 auto &context=module.getContext();
 auto integer=[&](unsigned bits,uint64_t value)->Constant * {
  return ConstantInt::get(IntegerType::get(context,bits),value);
 };
 auto metadata=[&](unsigned bits,uint64_t value)->Metadata * {
  return ConstantAsMetadata::get(integer(bits,value));
 };
 auto currentArea=[&]()->const CpuAreaView & {
  if (!area) report_fatal_error("CPU source area offset is unavailable");
  return *area;
 };
 auto offset=[&](StringRef symbol)->unsigned {
  auto variables=image.find(BTF_KIND_VAR,symbol);
  if (variables.empty()) report_fatal_error("CPU source symbol binding is unavailable");
  auto displacement=cpuAreaOffset(image,currentArea(),symbol,image.type(variables[0])->type);
  if (!displacement) report_fatal_error("CPU source area offset is unavailable");
  return *displacement;
 };
 bool changed=false;
 SmallVector<GlobalVariable *,16> coordinates;
 for (GlobalVariable &global:module.globals()) {
  if (auto *source=global.getMetadata("ebpfos.koperation.percpu-source")) {
   auto name=cast<MDString>(source->getOperand(0))->getString();
   auto *value=ConstantExpr::getIntToPtr(integer(64,offset(name)),global.getType());
   global.replaceAllUsesWith(value);
   coordinates.push_back(&global);
   changed=true;
  }
  auto *root=global.getMetadata("ebpfos.percpu.area.root");
  if (root && isa<MDString>(root->getOperand(0))) {
   const auto &boundArea=currentArea();
   global.setMetadata("ebpfos.percpu.area.root",MDNode::get(context,metadata(32,boundArea.size)));
   global.setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{
       metadata(32,boundArea.variable),metadata(32,boundArea.type)}));
   SmallVector<DIGlobalVariableExpression *,2> descriptions;global.getDebugInfo(descriptions);
   DIBuilder debug(module,true);
   for (auto *expression:descriptions) {
    auto *variable=expression->getVariable();
    auto *type=cast<DICompositeType>(variable->getType());
    auto *bound=debug.createStructType(type->getScope(),type->getName(),type->getFile(),
        type->getLine(),uint64_t(boundArea.size)*8,type->getAlignInBits(),type->getFlags(),
        nullptr,debug.getOrCreateArray({}));
    variable->replaceOperandWith(3,bound);
   }
   debug.finalize();changed=true;
  }
  if (x86_effects::cpuAreaSymbolic(global)) {
   auto variables=image.find(BTF_KIND_VAR,global.getName());
   if (variables.empty()) report_fatal_error("CPU source symbol binding is unavailable");
   global.setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{
       metadata(32,variables[0]),metadata(32,image.type(variables[0])->type)}));
   global.setMetadata("ebpfos.percpu.area",MDNode::get(context,{
       metadata(32,currentArea().variable),metadata(32,currentArea().type),
       metadata(32,offset(global.getName())),metadata(32,currentArea().size)}));
   changed=true;
  }
 }
 for (auto *coordinate:coordinates)coordinate->eraseFromParent();
 for (Function &function:module)for (Instruction &instruction:instructions(function)) {
  auto *call=dyn_cast<CallInst>(&instruction);
  auto *source=call ? x86_effects::cpuEffectSource(*call):nullptr;
  if (!source || !isa<MDString>(source->getOperand(0)))continue;
  auto symbol=cast<MDString>(source->getOperand(0))->getString();
  unsigned base=offset(symbol);
  uint64_t addend=mdconst::extract<ConstantInt>(source->getOperand(1))->getZExtValue();
  unsigned id=ebpfos::koperationFunction(*call);
  auto payload=*ebpfos::koperationPayload(*call);
  unsigned offsetBits=call->getMetadata("ebpfos.koperation.percpu-store") ? 20:24;
  uint64_t boundPayload=bindCpuPayload(payload,offsetBits,uint64_t(base)+addend,
      [](const char *message){report_fatal_error(message);});
  auto *assembly=cast<InlineAsm>(call->getCalledOperand());
  call->setCalledOperand(InlineAsm::get(assembly->getFunctionType(),
      koperation_data::koperationAssembly(id,boundPayload,call->arg_size()),
      assembly->getConstraintString(),assembly->hasSideEffects(),assembly->isAlignStack(),
      assembly->getDialect(),assembly->canThrow()));
  call->setMetadata("ebpfos.koperation.payload",MDNode::get(context,metadata(64,boundPayload)));
  call->addFnAttr(Attribute::get(context,"ebpfos.koperation.payload",std::to_string(boundPayload)));
  for (StringRef key:{"ebpfos.koperation.percpu-store","ebpfos.koperation.percpu-regstore",
                      "ebpfos.koperation.percpu-rmw","ebpfos.koperation.percpu-cmpxchg"})
   if (auto *effect=call->getMetadata(key)) {
    SmallVector<Metadata *,3> fields(effect->op_begin(),effect->op_end());
    fields[1]=metadata(32,base+addend);
    call->setMetadata(key,MDNode::get(context,fields));
   }
  // The bound form keeps its source footprint for existing effect consumers,
  // and can be passed through census/codegen again without rebinding.
  call->setMetadata("ebpfos.koperation.percpu-source",MDNode::get(context,{
      metadata(32,base),metadata(64,addend),MDString::get(context,symbol)}));
  changed=true;
 }
 auto *root=module.getGlobalVariable("__percpu_area",true);
 if (root && area && root->getMetadata("ebpfos.percpu.area.root")) {
  auto vars=image.find(BTF_KIND_VAR,"this_cpu_off");
  auto id=koperation_data::descriptorId(module,"percpu_area_read64");
  // Retained calls still use source IDs until target rebinding.
  if (id && vars.size()==1 && module.getNamedMetadata("ebpfos.koperation.bindings") &&
      image.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_percpu_area_read64").size()==1)
   if (auto off=cpuAreaOffset(image,*area,"this_cpu_off",image.type(vars[0])->type))
    {
     SmallVector<CallInst *,8> reads;
     for (auto *user:root->users())
      if (auto *call=dyn_cast<CallInst>(user);call && call->arg_size()==1)
       reads.push_back(call);
     for (auto *read:reads)changed|=selectIndexedCpuObjects(*read,*root,id,*off);
    }
 }
 if (!changed)return false;
 // Replacing link constants can leave an instruction whose two operands have
 // become constants. Fold those instructions exactly as the original builder
 // did when it saw the numeric layout; this adds no optimization pipeline.
 bool folded;
 do {
  folded=false;
  for (Function &function:module)for (BasicBlock &block:function)
   for (Instruction &instruction:make_early_inc_range(block)) {
    Constant *value=ConstantFoldInstruction(&instruction,module.getDataLayout());
    if (!value)continue;
    instruction.replaceAllUsesWith(value);instruction.eraseFromParent();folded=true;
   }
 } while(folded);
 return changed;
}
} // namespace ebpfos::component_link
