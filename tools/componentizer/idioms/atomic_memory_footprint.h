// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/koperation_result.h"
#include "../btf_image.h"

namespace ebpfos {
struct AtomicMemoryFootprint { llvm::Value *address, *value; unsigned bytes; };
// The existing atomic descriptor writes this operand. This declares only its
// destination; it supplies no stored-value, lifetime or whole-call effect fact.
inline std::optional<AtomicMemoryFootprint> atomicMemoryFootprint(
    llvm::Instruction &instruction, const BTF &image) {
  using namespace llvm;
  auto *call=dyn_cast<CallInst>(&instruction);
  unsigned function=koperationFunction(instruction);
  if (!call || !function) return {};
  auto *native=image.type(function);
  auto *proto=native && btf_is_func(native) ? image.type(native->type) : nullptr;
  // Local add uses the same scalar destination as its source instruction.
  // It has no third comparison/selector operand. Preserve its write extent
  // when source lowering has replaced the assembly by this existing KOp.
  if (proto && btf_is_func_proto(proto) && btf_vlen(proto)==2 && call->arg_size()==2) {
    unsigned bytes=image.name(function)=="bpf_ebpfos_kop_local_add32" ? 4 :
        image.name(function)=="bpf_ebpfos_kop_local_add64" ? 8 : 0;
    auto payload=koperationPayload(*call);
    if(bytes && payload && *payload==function) {
      auto integer=[&](unsigned id) {
        auto *type=image.type(image.strip(id));
        return type && btf_is_int(type) && type->size==bytes &&
            btf_int_offset(type)==0 && btf_int_bits(type)==bytes*8;
      };
      auto *pointer=image.type(image.strip(btf_params(proto)[0].type));
      auto access=koperationMemoryAccess(*call,call->getArgOperandUse(0));
      if(integer(proto->type) && pointer && btf_is_ptr(pointer) && integer(pointer->type) &&
          integer(btf_params(proto)[1].type) && call->getArgOperand(1)->getType()->isIntegerTy(bytes*8) &&
          access && access->writes && access->bytes==bytes)
        return AtomicMemoryFootprint{call->getArgOperand(0),call->getArgOperand(1),bytes};
    }
  }
  // The already-lowered locked BTS/BTR recipes retain their selected word
  // and its fixed write footprint, just like the three-operand atomics.
  // The bit index is not a stored-value fact. The normal BTF leaf/offset and
  // verifier checks still establish the destination and updated value.
  if (proto && btf_is_func_proto(proto) && btf_vlen(proto)==2 &&
      image.name(function)=="bpf_ebpfos_kop_bit64" && call->arg_size()==2) {
    auto payload=koperationPayload(*call);
    if (!payload || (*payload>>8)!=function ||
        ((*payload&255)!=2 && (*payload&255)!=3)) return {};
    auto integer=[&](unsigned id) {
      auto *type=image.type(image.strip(id));
      return type && btf_is_int(type) && type->size==8 &&
          btf_int_offset(type)==0 && btf_int_bits(type)==64;
    };
    auto *pointer=image.type(image.strip(btf_params(proto)[0].type));
    if (!integer(proto->type) || !pointer || !btf_is_ptr(pointer) ||
        !integer(pointer->type) || !integer(btf_params(proto)[1].type) ||
        !call->getType()->isIntegerTy(64) ||
        !call->getArgOperand(1)->getType()->isIntegerTy(64)) return {};
    auto access=koperationMemoryAccess(*call,call->getArgOperandUse(0));
    if (!access || !access->writes || access->bytes!=8) return {};
    return AtomicMemoryFootprint{call->getArgOperand(0),nullptr,8};
  }
  if (call->arg_size()!=3) return {};
  if (!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=3) return {};
  std::string name=image.name(function);
  bool local=name=="bpf_ebpfos_kop_local_cmpxchg32" || name=="bpf_ebpfos_kop_local_cmpxchg64";
  unsigned bytes=(name=="bpf_ebpfos_kop_atomic32" || name=="bpf_ebpfos_kop_local_cmpxchg32") ? 4 :
      (name=="bpf_ebpfos_kop_atomic64" || name=="bpf_ebpfos_kop_local_cmpxchg64") ? 8 : 0;
  if (!bytes) return {};
  if(local) {
    auto payload=koperationPayload(*call);
    if(!payload || *payload!=function)return {};
  }
  auto integer=[&](unsigned id) {
    auto *type=image.type(image.strip(id));
    return type && btf_is_int(type) && type->size==bytes;
  };
  auto *pointer=image.type(image.strip(btf_params(proto)[0].type));
  if (!integer(proto->type) || !pointer || !btf_is_ptr(pointer) ||
      !integer(pointer->type)) return {};
  for (unsigned index=1;index<3;++index)
    if (!integer(btf_params(proto)[index].type) ||
        !call->getArgOperand(index)->getType()->isIntegerTy(bytes*8)) return {};
  auto access=koperationMemoryAccess(*call,call->getArgOperandUse(0));
  if (!access || !access->writes || access->bytes!=bytes) return {};
  return AtomicMemoryFootprint{call->getArgOperand(0),call->getArgOperand(1),bytes};
}
}
