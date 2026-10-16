// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "callback_formal_name.h"
namespace ebpfos::native_set {
inline std::string stringContractName(llvm::StringRef original,unsigned index) {
  return "__ebpfos_native_string_"+std::to_string(index)+"_"+original.str();
}
inline bool stringContractName(llvm::StringRef name,llvm::StringRef &original,unsigned &index) {
  auto complete=name;if(!name.consume_front("__ebpfos_native_string_"))return false;
  auto parts=name.split('_');original=parts.second;
  return !parts.first.getAsInteger(10,index) && index<5 && callbackIdentifier(original) &&
      stringContractName(original,index)==complete;
}
}
