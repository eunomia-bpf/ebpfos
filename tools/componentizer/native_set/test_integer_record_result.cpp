// SPDX-License-Identifier: GPL-2.0-only
#include "integer_record_result.h"
#include <llvm/IR/LLVMContext.h>
#include <llvm/IR/DerivedTypes.h>
#include <cassert>
#include <cstdio>
int main() {
  llvm::LLVMContext context; unsigned checks = 0;
  for (unsigned bytes : {1u, 2u, 4u, 8u}) for (unsigned mode = 0; mode < 18; ++mode) {
    auto *types = btf__new_empty();
    int scalar = btf__add_int(types, "scalar", bytes, mode == 17 ? BTF_INT_BOOL : 0);
    int field = scalar;
    if (mode == 1) field = btf__add_ptr(types, scalar);
    if (mode == 2) field = btf__add_float(types, "floating", 4);
    if (mode == 3) field = btf__add_const(types, scalar);
    if (mode == 4) field = btf__add_type_tag(types, "protected", scalar);
    if (mode == 5) field = btf__add_typedef(types, "alias", scalar);
    int record = btf__add_struct(types, "record", mode == 6 ? 16 : bytes);
    assert(btf__add_field(types, "value", field, mode == 7 ? 8 : 0, mode == 8 ? bytes * 8 : 0) == 0);
    if (mode == 9) assert(btf__add_field(types, "other", scalar, bytes * 8, 0) == 0);
    if (mode == 10) assert(btf__add_decl_tag(types, "field:protected", record, 0) > 0);
    int input = record;
    if (mode == 11) input = btf__add_typedef(types, "record_alias", record);
    if (mode == 12) input = btf__add_const(types, record);
    if (mode == 13) {
      input = btf__add_struct(types, "outer", bytes);
      assert(btf__add_field(types, "inner", record, 0, 0) == 0);
    }
    llvm::Type *physical = llvm::Type::getIntNTy(context, mode == 14 ? bytes * 8 + 1 : bytes * 8);
    if (mode == 15) physical = llvm::PointerType::get(context, 0);
    if (mode == 16) physical = llvm::Type::getVoidTy(context);
    bool expected = mode == 0 || mode == 5 || mode == 6 || mode == 11 || mode == 13 || mode == 17;
    assert(ebpfos::native_set::integerRecordResult(types, physical, input) == expected);
    ++checks; btf__free(types);
  }
  // Every byte of these records carries an integer field, across either
  // one or two native return registers. Reordered or truncated words fail.
  for (unsigned bytes = 1; bytes <= 16; ++bytes) {
    auto *types = btf__new_empty();
    int byte = btf__add_int(types, "byte", 1, 0);
    int array = btf__add_array(types, byte, byte, bytes);
    int record = btf__add_struct(types, "bytes", bytes);
    assert(btf__add_field(types, "data", array, 0, 0) == 0);
    llvm::Type *physical = llvm::Type::getIntNTy(context, bytes * 8);
    if (bytes > 8) physical = llvm::StructType::get(context,
        {llvm::Type::getInt64Ty(context), llvm::Type::getIntNTy(context, (bytes - 8) * 8)});
    assert(ebpfos::native_set::integerRecordResult(types, physical, record));
    if (bytes > 8) assert(!ebpfos::native_set::integerRecordResult(types,
        llvm::Type::getInt64Ty(context), record));
    ++checks; btf__free(types);
  }
  std::printf("integer_record_result_controls,%u\n", checks);
}
