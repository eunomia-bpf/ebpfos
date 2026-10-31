// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "native_record_words.h"
#include "../btf_image.h"
#include <llvm/IR/Function.h>

namespace ebpfos::native_set {
// Preserve Clang's x86 value ABI. Logical BTF records keep their identity;
// byval and sret attributes describe storage, not executable adapters.
template<class Scalar, class Storage>
inline bool nativeValueABI(llvm::Function &function, const btf *types,
                           const btf_type *prototype, Scalar scalar,
                           Storage storage) {
  using namespace llvm;
  unsigned fixed=0;bool variadic=false;
  if (!functionParameters(prototype,fixed,variadic) || function.isVarArg()!=variadic)return false;
  unsigned physical = 0, registers = 0;
  auto *result = component_link::scalarRecordType(types, prototype->type);
  bool hidden = function.arg_size() && function.getArg(0)->hasStructRetAttr();
  if (hidden) {
    auto &buffer = *function.getArg(physical++);
    if (!function.getReturnType()->isVoidTy() || !result ||
        (!btf_is_struct(result) && !btf_is_union(result)) ||
        !storage(buffer.getParamStructRetType(), prototype->type))return false;
    registers = 1;
  } else if (!scalar(function.getReturnType(), prototype->type) &&
             !integerRecordResult(types, function.getReturnType(), prototype->type) &&
             !nativeRecordResult(types, function.getReturnType(), prototype->type))return false;
  for (unsigned logical = 0; logical < fixed; ++logical) {
    unsigned id = btf_params(prototype)[logical].type;
    auto *type = component_link::scalarRecordType(types, id);
    if (!type)return false;
    if((btf_is_struct(type) || btf_is_union(type)) && !type->size) {
      std::array<NativeWord,2> occupied{};
      if(!nativeRecordWords(types,id,0,occupied) || occupied[0].bits || occupied[1].bits)return false;
      continue;
    }
    if(physical==function.arg_size())return false;
    auto &argument = *function.getArg(physical);
    if (argument.hasByValAttr()) {
      if ((!btf_is_struct(type) && !btf_is_union(type)) ||
          !storage(argument.getParamByValType(), id))return false;
      unsigned alignment=cell_abi_type_alignment(types,id);
      if(alignment==~0u || (alignment &&
          argument.getParamAlign().valueOrOne().value()!=std::max(8u,alignment)))return false;
      if (type->size <= 16) {
        std::array<NativeWord,2> occupied{};
        if (nativeRecordWords(types,id,0,occupied)) {
          unsigned words=(occupied[0].bits!=0)+(occupied[1].bits!=0);
          if(registers+words<=6)return false;
        }
      }
      ++physical;
      continue;
    }
    bool wideScalar=btf_is_int(type) && type->size==16;
    if (btf_is_struct(type) || btf_is_union(type) || wideScalar) {
      std::array<NativeWord,2> occupied{};
      if(!nativeRecordWords(types,id,0,occupied))return false;
      unsigned words=(occupied[0].bits!=0)+(occupied[1].bits!=0);
      // Clang keeps a single-eightbyte record as a value argument even
      // after GP registers are exhausted. Larger records require byval.
      if(registers+words>6 && !wideScalar && !(words==1 && type->size<=8))return false;
      if(wideScalar && scalar(argument.getType(),id)) {
        ++physical;registers=std::min(6u,registers+words);continue;
      }
      for(auto &part:occupied) {
        if(!part.bits)continue;
        if(physical==function.arg_size())return false;
        auto &word=*function.getArg(physical++);
        if(word.hasByValAttr() || word.hasStructRetAttr() ||
           !nativeWordMatches(word.getType(),part))return false;
      }
      registers=std::min(6u,registers+words);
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
