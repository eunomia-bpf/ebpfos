// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Function.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/BinaryFormat/Dwarf.h"

namespace asm_lifter {
// This source ABI fact survives removal of a callee's body/debug scope during
// unit extraction. It concerns DF only, not LLVM argument register placement.
inline bool ordinaryDirectionABI(llvm::Function *callee) {
  using namespace llvm;
  if (!callee || callee->isIntrinsic() || callee->hasFnAttribute(Attribute::Naked) ||
      callee->hasFnAttribute("ebpfos.asm.register-abi")) return false;
  if (callee->getCallingConv()==CallingConv::C) return true;
  if (callee->getCallingConv()!=CallingConv::Fast) return false;
  if (callee->hasFnAttribute("ebpfos.asm.c-direction-abi")) return true;
  auto *subprogram=callee->getSubprogram();
  auto *unit=subprogram?subprogram->getUnit():nullptr;
  auto *type=subprogram?subprogram->getType():nullptr;
  if (!unit || !type || (type->getCC() && type->getCC()!=dwarf::DW_CC_normal &&
      type->getCC()!=dwarf::DW_CC_nocall)) return false;
  switch (unit->getSourceLanguage()) {
  case dwarf::DW_LANG_C:case dwarf::DW_LANG_C89:case dwarf::DW_LANG_C99:case dwarf::DW_LANG_C11:return true;
  default:return false;
  }
}
// A translated register entry does not acquire the source C argument ABI.
// Its separate decoded summary says only that clear DF remains clear. Keep
// the same incoming-state check at every caller and across unit extraction.
inline bool clearDirectionCallee(llvm::Function *callee) {
  return ordinaryDirectionABI(callee) ||
      (callee && !callee->hasFnAttribute(llvm::Attribute::Naked) &&
       (callee->getCallingConv()==llvm::CallingConv::C ||
        callee->getCallingConv()==llvm::CallingConv::Fast) &&
       callee->hasFnAttribute("ebpfos.asm.df-preserves-if-clear"));
}
} // namespace asm_lifter
