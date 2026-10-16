// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/StringRef.h"
namespace ebpfos::native_set {
// Names describe an ABI projection, never permission or a source type. Both
// the original and projected prototypes must still be read from image BTF.
inline bool nullFormalName(llvm::StringRef &name,unsigned &mask) {
  if(!name.consume_front("__ebpfos_native_null_"))return false;
  auto parts=name.split('_');
  if(parts.first.empty() || parts.first.getAsInteger(10,mask) || !mask ||
      mask>65535 || parts.second.empty())return false;
  name=parts.second;return true;
}
}
