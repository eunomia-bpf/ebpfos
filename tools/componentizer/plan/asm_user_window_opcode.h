// SPDX-License-Identifier: MIT
#pragma once
namespace asm_lifter {
// LLVM MC can omit ignored legacy prefixes from MCInst flags. Source STAC
// and CLAC use their exact three-byte forms before acquiring/releasing a token.
template <typename Instruction>
inline bool exactUserWindowTransition(const Instruction &item) {
  return item.size==3 && !item.inst.getFlags() && !item.inst.getNumOperands() &&
      !item.recovery && !item.branch && !item.hasRelocation;
}
} // namespace asm_lifter
