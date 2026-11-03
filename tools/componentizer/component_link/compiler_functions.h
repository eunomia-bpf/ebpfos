// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/StringExtras.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Module.h"
#include <set>

namespace ebpfos {
// A compiler implementation function still has global BTF linkage, so its
// argument contract is checked independently. Its symbol is local to the
// producing unit, rather than a Linux export shared by separately compiled
// products. The attribute's nonempty value records an applied namespace.
inline constexpr llvm::StringLiteral UnitLocalFunction = "ebpfos.unit.local";

inline bool unitLocalCompilerFunction(const llvm::Function &function) {
  if(function.hasFnAttribute(UnitLocalFunction))return true;
  // Retained products predate the explicit role. This is the existing
  // storage-call producer's synthetic debug unit, not a Linux source unit.
  auto *scope=function.getSubprogram();
  return scope && scope->isDistinct() && scope->getUnit() && scope->getFile() &&
      scope->getUnit()->getProducer()=="CPU storage calls" &&
      scope->getFile()->getFilename()=="cpu-native-calls.c";
}

inline unsigned scopeCompilerFunctions(llvm::Module &module,llvm::StringRef owner,
                                       const std::set<std::string> &exports) {
  if(owner.empty())return 0;
  unsigned count=0;
  for(llvm::Function &function:module) {
    if(function.isDeclaration() || function.hasLocalLinkage() ||
        exports.count(function.getName().str()) ||
        !unitLocalCompilerFunction(function))continue;
    auto role=function.getFnAttribute(UnitLocalFunction);
    if(role.isValid() && !role.getValueAsString().empty())continue;
    function.setName(function.getName()+".unit."+llvm::toHex(owner));
    if(auto *scope=function.getSubprogram())
      scope->replaceLinkageName(llvm::MDString::get(module.getContext(),function.getName()));
    function.addFnAttr(UnitLocalFunction,owner);
    ++count;
  }
  return count;
}
}
