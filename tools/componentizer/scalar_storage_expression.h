// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/ArrayRef.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include <cstdint>
#include <vector>
namespace ebpfos {
struct StorageValueOperation { uint64_t code; uint64_t argument=0; };
// A computed debug value is a storage description only when it reads exactly
// that complete scalar and leaves its bits unchanged. Arithmetic is modeled
// modulo the DWARF stack width; no second read, address offset or branch fits.
inline bool identityScalarStorage(llvm::ArrayRef<StorageValueOperation> ops,unsigned bytes) {
  using namespace llvm::dwarf;
  if((bytes!=1 && bytes!=2 && bytes!=4 && bytes!=8) || ops.size()<2 ||
      ops.front().code!=DW_OP_deref_size || ops.front().argument!=bytes ||
      ops.back().code!=DW_OP_stack_value)return false;
  struct Value { uint64_t factor,constant; };
  std::vector<Value> stack{{1,0}};
  for(auto op:ops.drop_front().drop_back()) {
    if(op.code>=DW_OP_lit0 && op.code<=DW_OP_lit31) {
      stack.push_back({0,op.code-DW_OP_lit0});continue;
    }
    if(op.code==DW_OP_constu || op.code==DW_OP_consts) {
      stack.push_back({0,op.argument});continue;
    }
    if(op.code==DW_OP_not || op.code==DW_OP_neg) {
      if(stack.empty())return false;
      auto &v=stack.back();v.factor=0-v.factor;
      v.constant=(op.code==DW_OP_not)?~v.constant:0-v.constant;continue;
    }
    if(stack.size()<2)return false;
    auto b=stack.back();stack.pop_back();auto &a=stack.back();
    if(op.code==DW_OP_plus) {a.factor+=b.factor;a.constant+=b.constant;}
    else if(op.code==DW_OP_minus) {a.factor-=b.factor;a.constant-=b.constant;}
    else if(op.code==DW_OP_mul && (!a.factor || !b.factor)) {
      a.factor=a.factor*b.constant+b.factor*a.constant;a.constant*=b.constant;
    } else return false;
  }
  return stack.size()==1 && stack[0].factor==1 && !stack[0].constant;
}
} // namespace ebpfos
