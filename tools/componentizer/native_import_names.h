// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Module.h"
#include <optional>
#include <string>

namespace ebpfos {
// libbpf resolves a kfunc declaration's ___ flavor to its native BTF name.
// Use that ordinary relocation mechanism when the source image also retains
// a compiled definition of the same function. Keep every original body and
// reference intact; the verifier still checks the native prototype.
inline std::optional<std::string> nativeImportName(llvm::Module &module,
    llvm::StringRef name, llvm::FunctionType *type) {
  auto available=[&](llvm::StringRef candidate) {
    auto *value=module.getNamedValue(candidate);
    if (!value)return true;
    auto *function=llvm::dyn_cast<llvm::Function>(value);
    return function && function->isDeclaration() &&
        function->getFunctionType()==type && function->getSection()==".ksyms";
  };
  if (available(name))return name.str();
  std::string flavored=(name+"___ebpfos_compiler").str();
  if (available(flavored))return flavored;
  return std::nullopt;
}
} // namespace ebpfos
