// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Function.h"
#include "llvm/ADT/SmallVector.h"
namespace ebpfos::native_set {
// Pointers always remain ordinary checked arguments. If a pointer occurs
// beyond the four direct slots, move all pointers into those slots and put
// only integer values in the scalar packet. Both exporters use this order.
inline llvm::SmallVector<unsigned,16> scalarPacketOrder(const llvm::Function &function) {
  llvm::SmallVector<unsigned,16> order;
  bool rearrange=false;
  for(const auto &argument:function.args())
    rearrange |= argument.getArgNo()>=4 && argument.getType()->isPointerTy();
  if(rearrange) {
    for(const auto &argument:function.args())
      if(argument.getType()->isPointerTy())order.push_back(argument.getArgNo());
    if(order.size()>4)return {};
    for(const auto &argument:function.args())
      if(!argument.getType()->isPointerTy())order.push_back(argument.getArgNo());
  } else for(unsigned i=0;i<function.arg_size();++i)order.push_back(i);
  return order;
}
inline bool scalarPacketReordered(llvm::ArrayRef<unsigned> order) {
  for(unsigned i=0;i<order.size();++i)if(order[i]!=i)return true;
  return false;
}
}
