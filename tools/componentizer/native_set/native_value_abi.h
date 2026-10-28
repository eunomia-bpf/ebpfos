// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "integer_record_result.h"
#include <llvm/IR/Function.h>

namespace ebpfos::native_set {
// Preserve Clang's x86 value ABI. Logical BTF records keep their identity;
// byval and sret attributes describe storage, not executable adapters.
template<class Scalar, class Storage>
inline bool nativeValueABI(llvm::Function &function, const btf *types,
                           const btf_type *prototype, Scalar scalar,
                           Storage storage) {
  using namespace llvm;
  if (!prototype || !btf_is_func_proto(prototype) || function.isVarArg())return false;
  unsigned physical = 0, registers = 0;
  auto *result = component_link::scalarRecordType(types, prototype->type);
  bool hidden = function.arg_size() && function.getArg(0)->hasStructRetAttr();
  if (hidden) {
    auto &buffer = *function.getArg(physical++);
    if (!function.getReturnType()->isVoidTy() || !result ||
        (!btf_is_struct(result) && !btf_is_union(result)) || result->size <= 16 ||
        !storage(buffer.getParamStructRetType(), prototype->type))return false;
    registers = 1;
  } else if (!scalar(function.getReturnType(), prototype->type) &&
             !integerRecordResult(types, function.getReturnType(), prototype->type))return false;
  for (unsigned logical = 0; logical < btf_vlen(prototype); ++logical) {
    unsigned id = btf_params(prototype)[logical].type;
    auto *type = component_link::scalarRecordType(types, id);
    if (!type || physical == function.arg_size())return false;
    auto &argument = *function.getArg(physical);
    if (argument.hasByValAttr()) {
      if ((!btf_is_struct(type) && !btf_is_union(type)) ||
          !storage(argument.getParamByValType(), id))return false;
      if (type->size <= 16) {
        if (!integerRecordResultBits(types,id))return false;
        std::array<unsigned,2> occupied{};
        integerRecordWords(types,id,0,occupied);
        unsigned words=(occupied[0]!=0)+(occupied[1]!=0);
        if (registers+words<=6)return false;
      }
      ++physical;
      continue;
    }
    if (btf_is_struct(type) || btf_is_union(type)) {
      unsigned bits = integerRecordResultBits(types, id);
      if (!bits)return false;
      std::array<unsigned, 2> occupied{};
      integerRecordWords(types, id, 0, occupied);
      unsigned words = (occupied[0] != 0) + (occupied[1] != 0);
      if (registers + words > 6)return false;
      for (unsigned width : occupied) {
        if (!width)continue;
        if (physical == function.arg_size())return false;
        auto &word = *function.getArg(physical++);
        auto *integer = dyn_cast<IntegerType>(word.getType());
        if (!integer || word.hasByValAttr() || word.hasStructRetAttr() ||
            integer->getBitWidth() < width || integer->getBitWidth() > 64)return false;
      }
      registers += words;
    } else {
      if (argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
          argument.hasPreallocatedAttr() || !scalar(argument.getType(), id))return false;
      ++physical;
      if (registers < 6)++registers;
    }
  }
  return physical == function.arg_size();
}
}
