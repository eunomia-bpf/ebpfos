// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include <functional>
#include <map>
#include <set>
#include <string>
namespace wk {
// Calls outside this cut keep the native ABI. The kernel stack walk follows
// local calls and function addresses, including callbacks passed to native
// iterators. Cycles among these bodies cannot form a finite BPF stack walk.
inline bool hasLocalRecursion(const llvm::Module &module,
                              const std::set<std::string> &members) {
  std::map<const llvm::Function *,unsigned> state;
  std::function<bool(const llvm::Function *)> visit=[&](const llvm::Function *function) {
    if(!function || function->isDeclaration() || !members.count(function->getName().str()))return false;
    unsigned &color=state[function];if(color)return color==1;
    color=1;
    std::function<bool(const llvm::Value *)> reference=[&](const llvm::Value *value) {
      value=value->stripPointerCastsAndAliases();
      if(auto *callee=llvm::dyn_cast<llvm::Function>(value))return visit(callee);
      // Native global storage retains its own function pointers. Only
      // instruction constants materialize BPF function-address operands.
      if(auto *constant=llvm::dyn_cast<llvm::Constant>(value))
        if(!llvm::isa<llvm::GlobalValue>(constant))
          for(const auto &operand:constant->operands())if(reference(operand.get()))return true;
      return false;
    };
    for(const auto &instruction:llvm::instructions(function))
      for(const auto &operand:instruction.operands())if(reference(operand.get()))return true;
    color=2;return false;
  };
  for(const auto &name:members)if(visit(module.getFunction(name)))return true;
  return false;
}
}
