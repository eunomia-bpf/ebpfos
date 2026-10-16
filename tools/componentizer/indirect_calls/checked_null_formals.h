// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/StringRef.h"
namespace ebpfos {
inline bool checkedDestructiveEntry(llvm::StringRef name) {
  return name.starts_with("__ebpfos_checked_destructive_status_p");
}
inline bool checkedStatusEntry(llvm::StringRef name) {
  return name.starts_with("__ebpfos_checked_status_p") || checkedDestructiveEntry(name);
}
inline unsigned checkedEntryNullMask(llvm::StringRef name) {
  auto at=name.find("_null");if(at==llvm::StringRef::npos)return 0;
  unsigned mask=0;auto suffix=name.substr(at+5);
  return !suffix.empty() && !suffix.getAsInteger(10,mask) && mask && mask<=65535 ? mask : ~0U;
}
}
