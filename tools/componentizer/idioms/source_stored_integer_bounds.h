// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "source_integer_bounds.h"

namespace ebpfos {
enum class StoredIntegerOperation { Assign, And, UnsignedMin };
struct SourceStoredIntegerBound {
  uint64_t maximum;
  bool guarded,interprocedural,exact;
};
// Source clamps constrain the value of this write. Keep this separate from
// image-wide argument inference: a writer observation adds no call contract.
inline std::optional<SourceIntegerBound> sourceStoredOperandBound(
    llvm::Value *value,llvm::Instruction &site,llvm::DominatorTree &dominance,
    llvm::SmallPtrSetImpl<llvm::Value *> &active,
    const SourceIntegerContext *context) {
  using namespace llvm;
  if(!value || !value->getType()->isIntegerTy() ||
      value->getType()->getIntegerBitWidth()>64 || isa<UndefValue>(value) ||
      isa<PoisonValue>(value))return {};
  SmallPtrSet<Value *,16> ordinary;
  auto result=sourceIntegerBound(value,site,dominance,ordinary,context);
  if(!active.insert(value).second)return result;
  auto done=make_scope_exit([&]{active.erase(value);});
  auto retain=[&](SourceIntegerBound bound) {
    if(!result || bound.maximum<result->maximum)result=bound;
  };
  auto representation=[](Value *operand) {
    unsigned width=operand->getType()->getIntegerBitWidth();
    return width==64 ? UINT64_MAX : (uint64_t(1)<<width)-1;
  };
  auto operandBound=[&](Value *operand)->std::optional<SourceIntegerBound> {
    if(!operand->getType()->isIntegerTy() ||
        operand->getType()->getIntegerBitWidth()>64 ||
        isa<UndefValue>(operand) || isa<PoisonValue>(operand))return {};
    auto bound=sourceStoredOperandBound(operand,site,dominance,active,context);
    return bound ? bound : std::optional<SourceIntegerBound>(
        SourceIntegerBound{representation(operand),false,false});
  };
  // Recompute source arithmetic in its actual integer width. Neither nuw/nsw
  // nor optimizer assumptions can exclude wrapping values for this evidence.
  if(auto *binary=dyn_cast<BinaryOperator>(value);binary &&
      (binary->getOpcode()==Instruction::Add || binary->getOpcode()==Instruction::Mul ||
       binary->getOpcode()==Instruction::And || binary->getOpcode()==Instruction::UDiv ||
       binary->getOpcode()==Instruction::LShr || binary->getOpcode()==Instruction::Shl)) {
    auto left=operandBound(binary->getOperand(0));
    auto right=operandBound(binary->getOperand(1));
    if(left && right) {
      unsigned width=value->getType()->getIntegerBitWidth();
      APInt a(width,left->maximum),b(width,right->maximum),maximum(width,0);
      bool proved=false,overflow=false;
      switch(binary->getOpcode()) {
      case Instruction::Add:
        maximum=a.uadd_ov(b,overflow);proved=!overflow;break;
      case Instruction::Mul:
        maximum=a.umul_ov(b,overflow);proved=!overflow;break;
      case Instruction::And:
        maximum=APInt(width,std::min(left->maximum,right->maximum));proved=true;break;
      case Instruction::UDiv:
      case Instruction::LShr:
      case Instruction::Shl:
        if(auto *constant=dyn_cast<ConstantInt>(binary->getOperand(1))) {
          uint64_t count=constant->getZExtValue();
          if(binary->getOpcode()==Instruction::UDiv && count) {
            maximum=a.udiv(constant->getValue());proved=true;
          } else if(binary->getOpcode()!=Instruction::UDiv && count<width) {
            if(binary->getOpcode()==Instruction::LShr) {
              maximum=a.lshr(count);proved=true;
            } else if(left->maximum<=(representation(value)>>count)) {
              maximum=a.shl(count);proved=true;
            }
          }
        }
        break;
      default:break;
      }
      if(proved)retain({maximum.getZExtValue(),left->guarded || right->guarded,
          left->interprocedural || right->interprocedural});
    }
  }
  if(isa<ZExtInst>(value) || isa<TruncInst>(value))
    if(auto bound=operandBound(cast<CastInst>(value)->getOperand(0))) {
      bound->maximum=std::min(bound->maximum,representation(value));retain(*bound);
    }
  // Only the intrinsic's unsigned operation has this property. A signed
  // minimum can retain negative values with large unsigned representations.
  if(auto *call=dyn_cast<CallInst>(value);call &&
      call->getIntrinsicID()==Intrinsic::umin && call->arg_size()==2)
    for(Value *operand:call->args())
      if(auto bound=sourceStoredOperandBound(operand,site,dominance,active,context))
        retain(*bound);
  if(auto *select=dyn_cast<SelectInst>(value)) {
    unsigned width=value->getType()->getIntegerBitWidth();
    uint64_t representation=width==64?UINT64_MAX:(uint64_t(1)<<width)-1;
    auto arm=[&](Value *operand,bool taken)->std::optional<SourceIntegerBound> {
      if(isa<UndefValue>(operand) || isa<PoisonValue>(operand))return {};
      auto bound=sourceStoredOperandBound(operand,site,dominance,active,context);
      uint64_t maximum=bound ? bound->maximum : representation;
      ConstantRange range=maximum==representation ? ConstantRange(width,true) :
          ConstantRange(APInt(width,0),APInt(width,maximum)+1);
      auto narrowed=sourceGuardRange(select->getCondition(),taken,operand,range);
      if(narrowed.isEmptySet())return {};
      return SourceIntegerBound{narrowed.getUnsignedMax().getZExtValue(),
          (bound && bound->guarded) || narrowed.getUnsignedMax().ult(range.getUnsignedMax()),
          bound && bound->interprocedural};
    };
    auto left=arm(select->getTrueValue(),true);
    auto right=arm(select->getFalseValue(),false);
    if(left && right)
      retain({std::max(left->maximum,right->maximum),left->guarded || right->guarded,
          left->interprocedural || right->interprocedural});
  }
  if(result && value->getType()->isIntegerTy(64) && result->maximum==UINT64_MAX)return {};
  return result;
}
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
    if(auto bound=sourceStoredOperandBound(operand,site,dominance,active,context)) {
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
