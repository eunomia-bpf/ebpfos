// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../component_link/native_scalar_record_abi.h"
#include <llvm/IR/Type.h>

namespace ebpfos::native_set {
// Clang's x86 C ABI already represents an INTEGER record result in RAX.
// Keep its logical BTF record; this only recognizes the existing physical
// result. Pointer fields and SSE/MEMORY classes cannot become scalar bits.
inline unsigned integerRecordResultBits(const btf *types, unsigned id) {
  auto *type = component_link::scalarRecordType(types, id);
  if (!type || !btf_is_struct(type) ||
      (type->size != 1 && type->size != 2 && type->size != 4 && type->size != 8))
    return 0;
  unsigned bytes = 0;
  return component_link::integerRecordAlignment(types, id, bytes) ? bytes * 8 : 0;
}
inline bool integerRecordResult(const btf *types, llvm::Type *physical, unsigned id) {
  unsigned bits = integerRecordResultBits(types, id);
  return bits && physical->isIntegerTy(bits);
}
}
