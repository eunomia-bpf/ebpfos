// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../indirect_calls/asm_memory_effects.h"
#include "../plan/koperation_result.h"

namespace ebpfos::native_set {
// Only decide whether assembly can name an allocation outside its LLVM
// operands. This neither lowers the instruction nor licenses an access.
inline bool kernelStorageAssemblyOperands(llvm::CallBase &call) {
  using namespace llvm;
  auto *assembly=dyn_cast<InlineAsm>(call.getCalledOperand());
  if(!assembly)return false;
  if(assembly->getAsmString().empty() || ebpfos::koperationFunction(call) ||
      ebpfos::protectedCallTarget(call))return true;
  // The normal x86 pass retargets the module even when it retains a source
  // instruction. Section lowering preserves its original source assembly.
  // Do not treat arbitrary target assembly as x86 merely because it parses.
  auto *original=call.getMetadata("u.original.asm");
  auto *text=original && original->getNumOperands()==1 ?
      dyn_cast_or_null<MDString>(original->getOperand(0)):nullptr;
  bool retainedX86=Triple(call.getModule()->getTargetTriple()).isBPF() &&
      text && !text->getString().empty();
  auto effects=ebpfos::assemblyMemoryEffects(call,retainedX86);
  if(!effects || effects->unknownReads || effects->unknownWrites ||
      effects->requiresNoRedZone)return false;
  asm_lifter::InlineBindings bindings;
  if(!bindings.bind(call,*assembly))return false;
  for(const auto &access:effects->accesses) {
    if(access.perCpu)return false;
    Value *address=nullptr;
    for(const auto &operand:bindings.operands)
      if(operand.reg=="R"+std::to_string(access.bank) && operand.value) {
        if(address && address!=operand.value)return false;
        address=operand.value;
      }
    if(!address || !address->getType()->isPointerTy() ||
        address->getType()->getPointerAddressSpace())return false;
  }
  return true;
}
}
