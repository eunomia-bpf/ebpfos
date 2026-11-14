// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../component_link/compiler_rcu_scopes.h"
#include "llvm/Object/ObjectFile.h"

namespace asm_lifter {
using namespace llvm;
// These records can change trap dispatch or supply a returning continuation.
// Their binding is a separate rule; a no-return annotation cannot replace it.
inline bool terminalTrapObject(const object::ObjectFile &object) {
  for (auto section:object.sections()) {
    StringRef name=cantFail(section.getName());
    if (section.getSize() && (name=="__bug_table" || name=="__ex_table" ||
        name==".altinstructions" || name=="__jump_table")) return false;
  }
  return true;
}
template<typename Instruction>
inline bool exactTerminalTrap(const Instruction &item) {
  return item.size==2 && !item.inst.getFlags() && !item.inst.getNumOperands() &&
      !item.recovery && !item.branch && !item.hasRelocation;
}
} // namespace asm_lifter
