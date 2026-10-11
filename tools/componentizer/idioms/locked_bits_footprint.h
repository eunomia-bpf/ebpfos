// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/koperation_result.h"
#include "../btf_image.h"

namespace ebpfos {
struct LockedBitsFootprint { llvm::Value *address,*mask; unsigned bytes; };
// Destination authority for the decoded locked AND/OR/XOR, not a stored-value
// fact. The proof computes and checks the actual updated value itself.
inline std::optional<LockedBitsFootprint> lockedBitsFootprint(
    llvm::Instruction &instruction,const BTF &image) {
  using namespace llvm;
  auto *call=dyn_cast<CallInst>(&instruction);
  unsigned function=koperationFunction(instruction);
  if (!call || !function || call->arg_size()!=2 ||
      !call->getArgOperand(1)->getType()->isIntegerTy(32)) return {};
  auto *native=image.type(function);
  if (!native || !btf_is_func(native)) return {};
  auto access=koperationMemoryAccess(*call,call->getArgOperandUse(0));
  if (!access || !access->writes || (access->bytes!=1 && access->bytes!=2)) return {};
  std::string suffix=std::to_string(access->bytes*8),name=image.name(function);
  if (name!="bpf_ebpfos_kop_locked_and"+suffix &&
      name!="bpf_ebpfos_kop_locked_or"+suffix &&
      name!="bpf_ebpfos_kop_locked_xor"+suffix) return {};
  return LockedBitsFootprint{call->getArgOperand(0),call->getArgOperand(1),access->bytes};
}
}
