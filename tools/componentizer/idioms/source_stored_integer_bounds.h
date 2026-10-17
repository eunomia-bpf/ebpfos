// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "source_integer_bounds.h"

namespace ebpfos {
enum class StoredIntegerOperation { Assign, And, UnsignedMin };
struct SourceStoredIntegerBound {
  uint64_t maximum;
  bool guarded,interprocedural,exact;
};
// Bounds on the new word, not the returned old word or an update amount.
// Assignment includes a decoded machine store's actual truncation. AND and
// unsigned minimum bound the new word independently of every possible old
// word. Other read/modify/write operations need an invariant on that old word.
inline std::optional<SourceStoredIntegerBound> sourceStoredIntegerBound(
    llvm::Value *operand,unsigned bits,StoredIntegerOperation operation,
    llvm::Instruction &site,llvm::DominatorTree &dominance,
    const SourceIntegerContext *context=nullptr) {
  using namespace llvm;
  if(!bits || bits>64 || !operand || !operand->getType()->isIntegerTy() ||
      operand->getType()->getIntegerBitWidth()>64 || isa<UndefValue>(operand) ||
      isa<PoisonValue>(operand) || !dominance.isReachableFromEntry(site.getParent()))return {};
  uint64_t maximum=bits==64 ? UINT64_MAX : (uint64_t(1)<<bits)-1;
  bool guarded=false,interprocedural=false,witnessed=false;
  if(auto *constant=dyn_cast<ConstantInt>(operand)) {
    maximum=constant->getValue().zextOrTrunc(bits).getZExtValue();
    witnessed=true;
  } else {
    SmallPtrSet<Value *,16> active;
    if(auto bound=sourceIntegerBound(operand,site,dominance,active,context)) {
      maximum=std::min(maximum,bound->maximum);
      guarded=bound->guarded;interprocedural=bound->interprocedural;
      witnessed=true;
    }
  }
  if(maximum==UINT64_MAX && !witnessed)return {};
  return SourceStoredIntegerBound{maximum,guarded,interprocedural,
      operation==StoredIntegerOperation::Assign && isa<ConstantInt>(operand)};
}
inline std::optional<StoredIntegerOperation> sourceAtomicStoredOperation(
    const llvm::AtomicRMWInst &instruction) {
  switch(instruction.getOperation()) {
    case llvm::AtomicRMWInst::Xchg:return StoredIntegerOperation::Assign;
    case llvm::AtomicRMWInst::And:return StoredIntegerOperation::And;
    case llvm::AtomicRMWInst::UMin:return StoredIntegerOperation::UnsignedMin;
    default:return {};
  }
}
} // namespace ebpfos
