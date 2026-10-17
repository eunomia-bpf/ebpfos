// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "literal_variadic_name.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Type.h"
namespace ebpfos::native_set {
inline std::string formattedListName(llvm::StringRef original,unsigned formatIndex,unsigned listIndex,
    llvm::StringRef profile,llvm::StringRef format,llvm::StringRef prefix) {
  return "__ebpfos_native_list_"+std::to_string(formatIndex)+"_"+std::to_string(listIndex)+"_"+
      (prefix.empty()?"none":prefix.str())+"_"+(profile.empty()?"none":profile.str())+"_"+literalVariadicBytes(format)+"_"+original.str();
}
inline bool formattedListName(llvm::StringRef name,llvm::StringRef &original,unsigned &formatIndex,
    unsigned &listIndex,std::string &profile,std::string &format,std::string &prefix) {
  if(!name.consume_front("__ebpfos_native_list_"))return false;
  auto a=name.split('_'),b=a.second.split('_');
  if(a.first.getAsInteger(10,formatIndex) || b.first.getAsInteger(10,listIndex) || formatIndex==listIndex)return false;
  auto saved=b.second.split('_');prefix=saved.first=="none"?"":saved.first.str();
  if(prefix.size()>6 || llvm::StringRef(prefix).find_first_not_of("0123456789")!=llvm::StringRef::npos)return false;
  auto c=saved.second.split('_');profile=c.first=="none"?"":c.first.str();
  // Reuse the canonical reversible byte encoding, including its validation.
  std::string temporary="__ebpfos_native_literal_words_1_"+c.first.str()+"_"+c.second.str();
  unsigned ignored=0;llvm::StringRef decoded;
  bool valid=literalVariadicName(temporary,decoded,ignored,profile,format);
  original=c.second.split('_').second;return valid;
}
inline llvm::SmallVector<unsigned,16> formattedListOrder(llvm::ArrayRef<llvm::Type *> logical) {
  llvm::SmallVector<unsigned,16> order;
  if(logical.size()<=5){for(unsigned i=0;i<logical.size();++i)order.push_back(i);return order;}
  for(unsigned i=0;i<logical.size();++i)if(logical[i]->isPointerTy())order.push_back(i);
  if(order.size()>4)return {};
  for(unsigned i=0;i<logical.size();++i)if(!logical[i]->isPointerTy())order.push_back(i);
  return order;
}
}
