// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/StringRef.h"
#include <string>
namespace ebpfos::native_set {
inline bool callbackIdentifier(llvm::StringRef name) {
  return !name.empty() && name.find_first_not_of(
      "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_") == llvm::StringRef::npos;
}
inline std::string callbackFormalName(llvm::StringRef original,unsigned index,llvm::StringRef callback) {
  return "__ebpfos_native_callback_"+std::to_string(index)+"_"+
      std::to_string(original.size())+"_"+original.str()+"_"+callback.str();
}
inline bool callbackFormalName(llvm::StringRef name,llvm::StringRef &original,
                              unsigned &index,llvm::StringRef &callback) {
  llvm::StringRef complete=name;
  if(!name.consume_front("__ebpfos_native_callback_"))return false;
  auto a=name.split('_');unsigned length=0;
  if(a.first.getAsInteger(10,index) || index>=16)return false;
  auto b=a.second.split('_');
  if(b.first.getAsInteger(10,length) || !length || b.second.size()<=length ||
      b.second[length]!='_')return false;
  original=b.second.take_front(length);callback=b.second.drop_front(length+1);
  return callbackIdentifier(original) && callbackIdentifier(callback) &&
      callbackFormalName(original,index,callback)==complete;
}
}
