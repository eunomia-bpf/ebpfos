// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include <set>
namespace ebpfos {
// Read the source ABI tags without the typed DINodeArray iterator: annotation
// tuples contain strings, not DINodes. Contradictory size/address roles refuse.
inline llvm::DenseMap<unsigned,unsigned> bufferSizeArguments(llvm::Function &function) {
  using namespace llvm;
  DenseMap<unsigned,unsigned> sizes;SmallPtrSet<DILocalVariable *,16> seen;
  std::set<unsigned> addresses,conflicts;
  auto *scope=function.getSubprogram();if (!scope)return sizes;
  auto inspect=[&](DILocalVariable *variable) {
    if (variable->getScope()!=scope || !variable->getArg() || !seen.insert(variable).second)return;
    auto *annotations=variable->getAnnotations().get();if (!annotations)return;
    unsigned argument=variable->getArg()-1;
    for (const MDOperand &operand:annotations->operands()) {
      auto *node=dyn_cast_or_null<MDNode>(operand.get());
      if (!node || node->getNumOperands()!=2)continue;
      auto *kind=dyn_cast<MDString>(node->getOperand(0));
      auto *value=dyn_cast<MDString>(node->getOperand(1));
      if (!kind || kind->getString()!="btf_decl_tag" || !value)continue;
      StringRef tag=value->getString();unsigned count;
      if (tag=="arg:address")addresses.insert(argument);
      if (tag.consume_front("arg:sz:") && !tag.getAsInteger(10,count)) {
        if (sizes.count(argument) && sizes[argument]!=count)conflicts.insert(argument);
        sizes[argument]=count;
      }
    }
  };
  for (DINode *node:scope->getRetainedNodes())if (auto *variable=dyn_cast<DILocalVariable>(node))inspect(variable);
  for (Instruction &instruction:instructions(function)) {
    if (auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(debug->getVariable());
    for (DPValue &debug:instruction.getDbgValueRange())inspect(debug.getVariable());
  }
  for (unsigned argument:addresses)sizes.erase(argument);
  for (unsigned argument:conflicts)sizes.erase(argument);
  return sizes;
}

}
