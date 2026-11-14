// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../idioms/percpu_area_types.h"
#include "../idioms/percpu_address.h"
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
  if (auto *source=global.getMetadata("ebpfos.percpu.source-coordinate")) {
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
