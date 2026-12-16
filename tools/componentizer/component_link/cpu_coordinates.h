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

// A symbolic operation already encodes its member-relative displacement.
// Check it before adding the image base, including the pre-addition bound.
inline std::optional<uint64_t> relocatedCpuPayload(llvm::CallInst &call,unsigned id,
                                                   unsigned base,uint64_t addend) {
 auto data=koperation_data::encodedEffectPayload(call,id);
 unsigned bits=call.getMetadata("ebpfos.koperation.percpu-store") ? 20:24;
 uint64_t mask=(uint64_t(1)<<bits)-1;
 if (!data || (*data&mask)!=addend || base>mask-addend)return {};
 return (*data&~mask)|(base+addend);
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
  auto *member=source->getNumOperands()==2 ?
      mdconst::dyn_extract<ConstantInt>(source->getOperand(1)):nullptr;
  if (!member || member->getBitWidth()!=64)report_fatal_error("invalid CPU source addend");
  uint64_t addend=member->getZExtValue();
  unsigned id=ebpfos::koperationFunction(*call);
  auto payload=relocatedCpuPayload(*call,id,base,addend);
  if (!payload)report_fatal_error("CPU source disagrees with instruction or exceeds descriptor range");
  uint64_t boundPayload=*payload;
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
