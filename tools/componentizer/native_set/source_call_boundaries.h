// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include "llvm/IR/Function.h"
#include <cstdlib>
namespace ebpfos::native_set {
// Preserve a declared native interface while its ordinary checked import is
// deferred. Specializing its body makes an unregistered outside function and
// loses the original call ABI. This only inhibits source transformations: the
// image prototype, argument contracts and actual import still need checking.
class SourceCallBoundaries {
  std::set<std::string> names;
public:
  SourceCallBoundaries() {
    if(const char *path=std::getenv("EBPFOS_NATIVE_SET")) {
      auto list=read(path);
      for(auto &[source,target]:list.sources)names.insert(source);
      for(auto &[native,row]:list.entries)names.insert(native);
    }
  }
  bool contains(const llvm::Function &function) const {
    return names.count(function.getName().str());
  }
};
} // namespace ebpfos::native_set
