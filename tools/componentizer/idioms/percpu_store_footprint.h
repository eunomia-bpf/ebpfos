// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/koperation_result.h"
#include "../btf_image.h"

namespace ebpfos {
// The original template is argument zero; the selected field is encoded in
// the descriptor payload. This recovers source writes for the loading table,
// never selected-pointer provenance or a nullability/lifetime assumption.
inline std::optional<std::pair<llvm::Value *,llvm::ConstantInt *>>
percpuStoreFootprint(llvm::Instruction &instruction,const BTF &image) {
  using namespace llvm;
  auto *call=dyn_cast<CallInst>(&instruction);
  unsigned function=koperationFunction(instruction);
  auto *record=call ? existingKoperationMetadata(*call,"ebpfos.koperation.percpu-store"):nullptr;
  if (!function || !record || record->getNumOperands()!=3 || call->arg_size()!=1)return {};
  ConstantInt *numbers[3];
  for (unsigned i=0;i<3;++i) {
    numbers[i]=mdconst::dyn_extract<ConstantInt>(record->getOperand(i));
    if (!numbers[i] || !numbers[i]->getType()->isIntegerTy(32))return {};
  }
  unsigned bits=numbers[0]->getZExtValue(),offset=numbers[1]->getZExtValue();
  if ((bits!=8 && bits!=16 && bits!=32 && bits!=64) || offset>32767 ||
      (bits<32 && numbers[2]->getValue().getActiveBits()>bits))return {};
  auto *native=image.type(function);
  if (!native || !btf_is_func(native) ||
      image.name(function)!="bpf_ebpfos_kop_percpu_store"+std::to_string(bits))return {};
  auto *root=dyn_cast<GlobalVariable>(call->getArgOperand(0));
  if (!root || !root->getMetadata("ebpfos.percpu.symbol") ||
      root->getAddressSpace() || root->isConstant() || root->isThreadLocal())return {};
  auto &layout=call->getModule()->getDataLayout();
  if (!root->getValueType()->isSized() ||
      layout.getTypeAllocSize(root->getValueType()).isScalable() ||
      offset>layout.getTypeAllocSize(root->getValueType()) ||
      bits/8>layout.getTypeAllocSize(root->getValueType())-offset)return {};
  auto *address=ConstantExpr::getGetElementPtr(Type::getInt8Ty(call->getContext()),root,
      ConstantInt::get(Type::getInt64Ty(call->getContext()),offset));
  auto word=numbers[2]->getValue();
  word=bits==64 ? word.sext(64):word.trunc(bits);
  return std::make_pair(address,ConstantInt::get(call->getContext(),word));
}
}
