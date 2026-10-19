// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Instructions.h>
#include <algorithm>
#include <cstdint>
#include <map>

namespace ebpfos::native_set {
using ScalarShiftBounds = std::map<unsigned, uint64_t>;
// A range on the original formal also bounds any zero extensions. Do not
// infer through truncation, arithmetic, a load or a pointer representation.
inline const llvm::Argument *scalarShiftArgument(const llvm::Value *value) {
  while (auto *extend = llvm::dyn_cast<llvm::ZExtInst>(value))
    value = extend->getOperand(0);
  return llvm::dyn_cast<llvm::Argument>(value);
}
// Intersect the requirements of every shift, including conditional arms.
// This deliberately yields a sufficient domain, not the largest C domain.
// The emitted kfunc argument tag enforces it at every compiled call site.
inline ScalarShiftBounds scalarShiftBounds(const llvm::Function &function) {
  ScalarShiftBounds result;
  for (const auto &instruction : llvm::instructions(function)) {
    const auto *op = llvm::dyn_cast<llvm::BinaryOperator>(&instruction);
    if (!op || !op->isShift() || !op->getType()->isIntegerTy()) continue;
    const auto *argument = scalarShiftArgument(op->getOperand(1));
    if (!argument || argument->getParent() != &function ||
        !argument->getType()->isIntegerTy()) continue;
    uint64_t maximum = op->getType()->getIntegerBitWidth() - 1;
    auto [position, inserted] = result.emplace(argument->getArgNo(), maximum);
    if (!inserted) position->second = std::min(position->second, maximum);
  }
  return result;
}
inline bool scalarShiftBounded(const llvm::Value *value, uint64_t width,
                               const ScalarShiftBounds &bounds) {
  const auto *argument = scalarShiftArgument(value);
  if (!argument) return false;
  auto found = bounds.find(argument->getArgNo());
  return found != bounds.end() && found->second < width;
}
} // namespace ebpfos::native_set
