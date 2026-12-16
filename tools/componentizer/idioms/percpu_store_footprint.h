// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/koperation_emitter.h"
#include "../btf_image.h"
#include "percpu_area_types.h"
#include <memory>

namespace ebpfos {
// The original template is argument zero; the selected field is encoded in
// the descriptor payload. This recovers source writes for the loading table,
// never selected-pointer provenance or a nullability/lifetime assumption.
struct PerCpuStoreFootprint {
  llvm::Value *first,*second; unsigned bytes;
  // A diagnostic GEP for a loaded/formal root; never inserted into the module.
  std::shared_ptr<llvm::GetElementPtrInst> address;
};
inline std::optional<PerCpuStoreFootprint>
percpuStoreFootprint(llvm::Instruction &instruction,const BTF &image) {
  using namespace llvm;
  auto *call=dyn_cast<CallInst>(&instruction);
  unsigned function=koperationFunction(instruction);
  auto *record=call ? existingKoperationMetadata(*call,"ebpfos.koperation.percpu-store"):nullptr;
  bool reg=false,rmw=false,compare=false;
  if (!record && call) {
    record=existingKoperationMetadata(*call,"ebpfos.koperation.percpu-regstore");reg=true;
  }
  if (!record && call) {
    record=existingKoperationMetadata(*call,"ebpfos.koperation.percpu-rmw");rmw=true;
  }
  if (!record && call) {
    record=existingKoperationMetadata(*call,"ebpfos.koperation.percpu-cmpxchg");compare=true;
  }
  reg |= rmw || compare;
  if (!function || !record || record->getNumOperands()!=(reg?2u:3u) ||
      call->arg_size()!=(compare?3u:reg?2u:1u))return {};
  ConstantInt *numbers[3];
  for (unsigned i=0;i<(reg?2u:3u);++i) {
    numbers[i]=mdconst::dyn_extract<ConstantInt>(record->getOperand(i));
    if (!numbers[i] || !numbers[i]->getType()->isIntegerTy(32))return {};
  }
  unsigned bits=numbers[0]->getZExtValue(),offset=numbers[1]->getZExtValue();
  bool area=StringRef(image.name(function)).starts_with("bpf_ebpfos_kop_percpu_area_");
  if ((bits!=8 && bits!=16 && bits!=32 && bits!=64) || offset>(area?0xffffff:32767) ||
      (!reg && bits<32 && numbers[2]->getValue().getActiveBits()>bits))return {};
  auto *native=image.type(function);
  if (!native || !btf_is_func(native))return {};
  bool flags=false;
  if (compare) {
    if (!area || image.name(function)!="bpf_ebpfos_kop_percpu_area_cmpxchg"+std::to_string(bits))return {};
  } else if (rmw) {
    bool matched=false;
    for (StringRef operation:{"add","sub","inc","dec","and","or","xor","xadd"})
      if (image.name(function)==(area?"bpf_ebpfos_kop_percpu_area_":"bpf_ebpfos_kop_percpu_")+operation.str()+std::to_string(bits)) {
        matched=true;flags=operation!="xadd";break;
      }
    if (!matched)return {};
  } else if (image.name(function)!=std::string(area?"bpf_ebpfos_kop_percpu_area_":"bpf_ebpfos_kop_percpu_")+(reg?"regstore":"store")+std::to_string(bits))return {};
  auto payload=koperation_data::encodedEffectPayload(*call,function);
  unsigned shift=area ? (reg ? 24:20):16;
  if (!payload || (*payload & ((1ULL<<shift)-1))!=offset)return {};
  uint64_t high=*payload>>shift;
  if (reg ? high>(flags ? 2U:0U) : high!=numbers[2]->getZExtValue())return {};
  auto *root=dyn_cast<GlobalVariable>(call->getArgOperand(0));
  if (!root) {
    auto *base=call->getArgOperand(0);
    if (!area || !base->getType()->isPointerTy() ||
        base->getType()->getPointerAddressSpace())return {};
    Value *value=nullptr;
    if (reg && !rmw && !compare) {
      value=call->getArgOperand(1);
      if (!value->getType()->isIntegerTy(64) &&
          !(bits==64 && value->getType()->isPointerTy()))return {};
    } else if (!reg) {
      auto word=numbers[2]->getValue();
      word=bits==64 ? word.sext(64):word.trunc(bits);
      value=ConstantInt::get(call->getContext(),word);
    }
    auto address=std::shared_ptr<GetElementPtrInst>(GetElementPtrInst::Create(
        Type::getInt8Ty(call->getContext()),base,
        ConstantInt::get(Type::getInt64Ty(call->getContext()),offset)));
    return PerCpuStoreFootprint{address.get(),value,bits/8,std::move(address)};
  }
  if (!root || !root->getMetadata("ebpfos.percpu.symbol") ||
      root->getAddressSpace() || root->isConstant() || root->isThreadLocal())return {};
  auto &layout=call->getModule()->getDataLayout();
  auto view=area ? cpuAreaView(image):std::optional<CpuAreaView>{};
  if (area && (!view || root->getName()!="__percpu_area" ||
      !root->getMetadata("ebpfos.percpu.area.root") || offset>view->size || bits/8>view->size-offset))return {};
  if (!area && (!root->getValueType()->isSized() ||
      layout.getTypeAllocSize(root->getValueType()).isScalable() ||
      offset>layout.getTypeAllocSize(root->getValueType()) ||
      bits/8>layout.getTypeAllocSize(root->getValueType())-offset))return {};
  auto *address=ConstantExpr::getGetElementPtr(Type::getInt8Ty(call->getContext()),root,
      ConstantInt::get(Type::getInt64Ty(call->getContext()),offset));
  // The source amount is not the new stored value. Keep value/provenance facts
  // unknown; this record supplies destination authority only.
  if (rmw || compare)return PerCpuStoreFootprint{address,nullptr,bits/8};
  if (reg) {
    if (!call->getArgOperand(1)->getType()->isIntegerTy(64) &&
        !(bits==64 && call->getArgOperand(1)->getType()->isPointerTy()))return {};
    return PerCpuStoreFootprint{address,call->getArgOperand(1),bits/8};
  }
  auto word=numbers[2]->getValue();
  word=bits==64 ? word.sext(64):word.trunc(bits);
  return PerCpuStoreFootprint{address,ConstantInt::get(call->getContext(),word),bits/8};
}
}
