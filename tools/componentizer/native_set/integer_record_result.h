// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../component_link/native_scalar_record_abi.h"
#include <llvm/IR/Type.h>
#include <llvm/IR/DerivedTypes.h>
#include <array>

namespace ebpfos::native_set {
// Clang already splits x86 INTEGER record results across RAX and RDX.
// Recognize that physical result while retaining the logical BTF record.
// Pointer and floating fields do not become untyped scalar capabilities.
inline unsigned integerRecordResultBits(const btf *types, unsigned id) {
  auto *type = component_link::scalarRecordType(types, id);
  if (!type || (!btf_is_struct(type) && !btf_is_union(type)) ||
      !type->size || type->size > 16)
    return 0;
  unsigned bytes = 0;
  return component_link::integerRecordAlignment(types, id, bytes, 0, 16, true) ? bytes * 8 : 0;
}
inline void integerRecordInterval(unsigned start,unsigned bits,
                                   std::array<unsigned,2> &words) {
  unsigned end=start+bits;
  for(unsigned lane=start/64;lane<2 && lane*64<end;++lane)
    words[lane]=std::max(words[lane],std::min(end,(lane+1)*64)-lane*64);
}
inline void integerRecordWords(const btf *types, unsigned id, unsigned offset,
                               std::array<unsigned, 2> &words) {
  auto *type = component_link::scalarRecordType(types, id);
  if (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type)) {
    integerRecordInterval(offset,type->size*8,words);
  } else if (btf_is_array(type)) {
    auto *array = btf_array(type);
    unsigned stride = btf__resolve_size(types, array->type) * 8;
    for (unsigned i = 0; i < array->nelems; ++i)
      integerRecordWords(types, array->type, offset + i * stride, words);
  } else {
    for (unsigned i = 0; i < btf_vlen(type); ++i) {
      unsigned start=offset+btf_member_bit_offset(type,i);
      unsigned width=btf_member_bitfield_size(type,i);
      if(width)integerRecordInterval(start,width,words);
      else integerRecordWords(types,btf_members(type)[i].type,start,words);
    }
  }
}
inline bool integerRecordResult(const btf *types, llvm::Type *physical, unsigned id) {
  unsigned bits = integerRecordResultBits(types, id);
  if (!bits) return false;
  std::array<unsigned, 2> occupied{};
  integerRecordWords(types, id, 0, occupied);
  std::vector<unsigned> words;
  for (unsigned width : occupied) if (width) words.push_back(width);
  auto fits = [](llvm::Type *word, unsigned minimum, unsigned maximum) {
    auto *integer = llvm::dyn_cast<llvm::IntegerType>(word);
    return integer && integer->getBitWidth() % 8 == 0 &&
        integer->getBitWidth() >= minimum && integer->getBitWidth() <= maximum;
  };
  if (words.size() == 1) return fits(physical, words[0], std::min(bits, 64u));
  auto *record = llvm::dyn_cast<llvm::StructType>(physical);
  return record && record->getNumElements() == 2 && words.size() == 2 &&
      fits(record->getElementType(0), words[0], 64) &&
      fits(record->getElementType(1), words[1], bits - 64);
}
}
