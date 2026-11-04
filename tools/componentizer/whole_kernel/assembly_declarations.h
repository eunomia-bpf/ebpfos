// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/asm_direction_flag.h"
#include "../idioms/assembly_dependencies.h"
#include "llvm/ADT/StringMap.h"

namespace whole_kernel {
// MC calls and runtime patch records are not LLVM operand uses. Retain
// their existing source declarations so ordinary lowering sees their ABI
// or original boot-capture binding.
// This discovers names only: unknown symbols and local labels gain no ABI,
// and alternatives still need configured instruction/effect lowering.
class AssemblyDeclarations {
  assembly_dependencies::Decoder decoder;
  llvm::StringMap<std::set<std::string>> templates;
public:
  std::set<std::string> forFunction(llvm::Function &function) {
    std::set<std::string> names;
    for (auto &instruction:llvm::instructions(function)) {
      auto *call=llvm::dyn_cast<llvm::CallBase>(&instruction);
      auto *assembly=call?llvm::dyn_cast<llvm::InlineAsm>(call->getCalledOperand()):nullptr;
      std::string text;
      if (!assembly || !asm_lifter::directionAssembly(*call,*assembly,text))continue;
      // Dialects are distinct parser inputs even when the text is identical.
      std::string key=std::to_string(assembly->getDialect())+":"+text;
      auto [where,inserted]=templates.try_emplace(key);
      if (inserted) {
        auto decoded=decoder.decode(text,assembly->getDialect()==llvm::InlineAsm::AD_ATT?0:1);
        where->second.insert(decoded.runtimeStorage.begin(),decoded.runtimeStorage.end());
        for (const auto &transfer:decoded.transfers)
          if (transfer.kind=="call" && !transfer.local && !transfer.target.empty())
            where->second.insert(transfer.target);
      }
      names.insert(where->second.begin(),where->second.end());
    }
    return names;
  }
};
} // namespace whole_kernel
