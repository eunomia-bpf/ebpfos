// SPDX-License-Identifier: GPL-2.0-only
// Parameter names and annotations are part of the native BTF contract.
#pragma once
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"

namespace ebpfos {
inline void copyParameterDebug(llvm::DIBuilder &debug, llvm::DISubprogram *target,
                               llvm::Function &source) {
  auto *original = source.getSubprogram();
  auto types = original->getType()->getTypeArray();
  for (unsigned i = 1; i < types.size(); ++i) {
    auto *type = llvm::dyn_cast_or_null<llvm::DIType>(types[i]);
    if (!type) continue;
    llvm::DILocalVariable *parameter = nullptr;
    for (auto *node : original->getRetainedNodes())
      if (auto *variable = llvm::dyn_cast<llvm::DILocalVariable>(node))
        if (variable->getArg() == i && variable->getScope() == original) {
          parameter = variable; break;
        }
    // The frontend can run this pass before finalizing retained nodes.
    // Inlined callees have their own argument numbers and BTF permissions.
    if (!parameter)
      for (auto &instruction : llvm::instructions(source))
        if (auto *intrinsic = llvm::dyn_cast<llvm::DbgVariableIntrinsic>(&instruction))
          if (intrinsic->getVariable()->getArg() == i &&
              intrinsic->getVariable()->getScope() == original) {
            parameter = intrinsic->getVariable(); break;
          }
    debug.createParameterVariable(target,
      parameter ? parameter->getName() : "arg" + std::to_string(i - 1), i,
      original->getFile(), original->getLine(), type, true,
      parameter ? parameter->getFlags() : llvm::DINode::FlagZero,
      parameter ? parameter->getAnnotations() : llvm::DINodeArray{});
  }
}
} // namespace ebpfos
