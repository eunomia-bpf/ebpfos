// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "callback_formal_name.h"
namespace ebpfos::native_set {
inline std::string objectFormalName(llvm::StringRef original,unsigned index,llvm::StringRef object,llvm::StringRef storage) {
  return "__ebpfos_native_object_"+std::to_string(index)+"_"+
      std::to_string(original.size())+"_"+original.str()+"_"+std::to_string(object.size())+"_"+object.str()+"_"+storage.str();
}
inline bool objectFormalName(llvm::StringRef name,llvm::StringRef &original,
                            unsigned &index,llvm::StringRef &object,llvm::StringRef &storage) {
  auto complete=name;
  if(!name.consume_front("__ebpfos_native_object_"))return false;
  auto a=name.split('_');unsigned length=0;
  if(a.first.getAsInteger(10,index) || index>=16)return false;
  auto b=a.second.split('_');
  if(b.first.getAsInteger(10,length) || !length || b.second.size()<=length || b.second[length]!='_')return false;
  original=b.second.take_front(length);auto tail=b.second.drop_front(length+1).split('_');unsigned n=0;
  if(tail.first.getAsInteger(10,n) || !n || tail.second.size()<=n || tail.second[n]!='_')return false;
  object=tail.second.take_front(n);storage=tail.second.drop_front(n+1);
  return callbackIdentifier(original) && callbackIdentifier(object) &&
      callbackIdentifier(storage) && objectFormalName(original,index,object,storage)==complete;
}
}
