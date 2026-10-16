// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/StringRef.h"
#include <string>
namespace ebpfos::native_set {
// Encode the source symbol injectively; LLVM local names need not be C names.
inline std::string cpuInstanceName(llvm::StringRef source) {
  std::string result="__ebpfos_cpu_instance_";
  for(unsigned char byte:source.bytes()) {
    static const char hex[]="0123456789abcdef";
    result+=hex[byte>>4];result+=hex[byte&15];
  }
  return result;
}
}
