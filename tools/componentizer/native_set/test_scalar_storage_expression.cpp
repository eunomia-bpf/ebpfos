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
  printf("%u identity/refusal checks passed\n",checks);
}
