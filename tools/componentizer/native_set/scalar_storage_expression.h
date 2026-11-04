// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/ArrayRef.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include <cstdint>
#include <optional>
#include <vector>
namespace ebpfos {
struct StorageValueOperation { uint64_t code; uint64_t argument=0; };
inline std::vector<StorageValueOperation>
storageValueOperations(const llvm::DIExpression *expression) {
  std::vector<StorageValueOperation> operations;
  for(auto op:expression->expr_ops())
    operations.push_back({op.getOp(),op.getNumArgs()?op.getArg(0):0});
  return operations;
}
struct ScalarStorageExpression { unsigned bytes; uint64_t factor,constant; };
// Recognize one scalar read followed by affine value operations, modeled
// modulo the DWARF stack width. No second read, address offset or branch fits.
// A logical source value may bind directly only through the identity check;
// a different encoding describes physical bytes with an unresolved contract.
inline std::optional<ScalarStorageExpression>
scalarStorageExpression(llvm::ArrayRef<StorageValueOperation> ops) {
  using namespace llvm::dwarf;
  unsigned bytes=ops.empty()?0:ops.front().argument;
  if((bytes!=1 && bytes!=2 && bytes!=4 && bytes!=8) || ops.size()<2 ||
      ops.front().code!=DW_OP_deref_size || ops.front().argument!=bytes ||
      ops.back().code!=DW_OP_stack_value)return {};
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
      if(stack.empty())return {};
      auto &v=stack.back();v.factor=0-v.factor;
      v.constant=(op.code==DW_OP_not)?~v.constant:0-v.constant;continue;
    }
    if(stack.size()<2)return {};
    auto b=stack.back();stack.pop_back();auto &a=stack.back();
    if(op.code==DW_OP_plus) {a.factor+=b.factor;a.constant+=b.constant;}
    else if(op.code==DW_OP_minus) {a.factor-=b.factor;a.constant-=b.constant;}
    else if(op.code==DW_OP_mul && (!a.factor || !b.factor)) {
      a.factor=a.factor*b.constant+b.factor*a.constant;a.constant*=b.constant;
    } else return {};
  }
  if(stack.size()!=1)return {};
  return ScalarStorageExpression{bytes,stack[0].factor,stack[0].constant};
}
inline bool identityScalarStorage(llvm::ArrayRef<StorageValueOperation> ops,unsigned bytes) {
  auto expression=scalarStorageExpression(ops);
  return expression && expression->bytes==bytes &&
      expression->factor==1 && !expression->constant;
}
} // namespace ebpfos
