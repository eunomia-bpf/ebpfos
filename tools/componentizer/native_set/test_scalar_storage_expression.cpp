// SPDX-License-Identifier: GPL-2.0-only
#include "../scalar_storage_expression.h"
#include <cassert>
#include <cstdio>
using namespace llvm::dwarf;
using Op=ebpfos::StorageValueOperation;
int main() {
  unsigned checks=0;
  for(unsigned bytes:{1,2,4,8}) {
    for(std::vector<Op> middle:std::vector<std::vector<Op>>{
        {},{{DW_OP_constu,1},{DW_OP_mul}},{{DW_OP_constu,63},{DW_OP_plus},{DW_OP_constu,63},{DW_OP_minus}},
        {{DW_OP_neg},{DW_OP_neg}},{{DW_OP_not},{DW_OP_not}},
        {{DW_OP_consts,UINT64_MAX},{DW_OP_mul},{DW_OP_consts,UINT64_MAX},{DW_OP_mul}}}) {
      std::vector<Op> expression{{DW_OP_deref_size,bytes}};
      expression.insert(expression.end(),middle.begin(),middle.end());expression.push_back({DW_OP_stack_value});
      assert(ebpfos::identityScalarStorage(expression,bytes));++checks;
    }
    for(std::vector<Op> middle:std::vector<std::vector<Op>>{
        {{DW_OP_constu,1},{DW_OP_plus}},{{DW_OP_not}},{{DW_OP_neg}},
        {{DW_OP_constu,0},{DW_OP_mul}},{{DW_OP_deref_size,bytes}},{{DW_OP_plus_uconst,0}},
        {{DW_OP_dup},{DW_OP_mul}},{{uint64_t(DW_OP_deref_size)+(uint64_t(1)<<32),bytes}}}) {
      std::vector<Op> expression{{DW_OP_deref_size,bytes}};
      expression.insert(expression.end(),middle.begin(),middle.end());expression.push_back({DW_OP_stack_value});
      assert(!ebpfos::identityScalarStorage(expression,bytes));++checks;
    }
    assert(!ebpfos::identityScalarStorage({{DW_OP_deref_size,bytes+1},{DW_OP_stack_value}},bytes));++checks;
    assert(!ebpfos::identityScalarStorage({{DW_OP_deref_size,bytes}},bytes));++checks;
  }
  assert(!ebpfos::identityScalarStorage({{DW_OP_deref_size,3},{DW_OP_stack_value}},3));++checks;
  assert(!ebpfos::identityScalarStorage({},1));++checks;
  for(unsigned bytes:{1,2,4,8}) {
    for(auto [factor,constant]:std::vector<std::pair<uint64_t,uint64_t>>{
        {1,0},{UINT64_MAX,1},{10,10},{20,uint64_t(-3)},{10000,0}}) {
      std::vector<Op> expression{{DW_OP_deref_size,bytes},{DW_OP_constu,factor},
          {DW_OP_mul},{DW_OP_constu,constant},{DW_OP_plus},{DW_OP_stack_value}};
      auto physical=ebpfos::scalarStorageExpression(expression);
      assert(physical && physical->bytes==bytes && physical->factor==factor &&
          physical->constant==constant);++checks;
    }
    assert(!ebpfos::scalarStorageExpression({{DW_OP_deref_size,bytes},
        {DW_OP_deref_size,bytes},{DW_OP_stack_value}}));++checks;
    assert(!ebpfos::scalarStorageExpression({{DW_OP_deref_size,bytes},
        {DW_OP_plus_uconst,0},{DW_OP_stack_value}}));++checks;
  }
  assert(!ebpfos::scalarStorageExpression({{DW_OP_deref_size,uint64_t(1)<<32|1},
      {DW_OP_stack_value}}));++checks;
  printf("%u identity/refusal checks passed\n",checks);
}
