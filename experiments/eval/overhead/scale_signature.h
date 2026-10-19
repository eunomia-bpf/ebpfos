// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "scale_observe.h"
#include "../../../tools/componentizer/component_link/native_scalar_record_abi.h"
#include <algorithm>
#include <cstring>
#include <string>

// Observe the actual native argument registers. The existing ABI classifier
// admits only complete scalar words in INTEGER records; it does not add an
// entry adapter, rewrite code or grant a pointer capability.
static inline scale_config signature(const btf *types, const std::string &name, const btf *compiled = nullptr) {
 scale_config cfg{}; cfg.period = 8;
 int id = btf__find_by_name_kind(types, name.c_str(), BTF_KIND_FUNC);
 if (id <= 0) return cfg;
 auto *func = btf__type_by_id(types, id); auto *proto = btf__type_by_id(types, func->type);
 cfg.argc = std::min(5u, unsigned(btf_vlen(proto)));
 auto *params = btf_params(proto);
 int physical_id = compiled ? btf__find_by_name_kind(compiled, name.c_str(), BTF_KIND_FUNC) : 0;
 auto *physical_func = physical_id > 0 ? btf__type_by_id(compiled, physical_id) : nullptr;
 auto *physical = physical_func ? btf__type_by_id(compiled, physical_func->type) : nullptr;
 std::vector<ebpfos::component_link::ScalarRecordWord> record_words;
 bool records = physical_func && ebpfos::component_link::scalarRecordInputs(
     types, id, compiled, physical_id) &&
     ebpfos::component_link::scalarRecordWords(types, id, record_words);
 if (records) cfg.argc = record_words.size();
 for (unsigned i = 0; i < cfg.argc; ++i) {
  if (records) { cfg.masks[i] = ~0ULL; continue; }
  int resolved = btf__resolve_type(types, params[i].type);
  auto *type = resolved > 0 ? btf__type_by_id(types, resolved) : nullptr;
  if (type && btf_is_ptr(type)) cfg.pointers |= 1u << i;
  // A compiler address word consumes all pointer bits, without dereferencing
  // them. Match those bits in both arms using its existing physical BTF type.
  if (physical && btf_is_func_proto(physical) && i < btf_vlen(physical)) {
   int id = btf__resolve_type(compiled, btf_params(physical)[i].type);
   auto *word = id > 0 ? btf__type_by_id(compiled, id) : nullptr;
   if (word && btf_is_int(word) && word->size == 8 &&
       !strcmp(btf__name_by_offset(compiled, word->name_off), "__ebpfos_address_bits"))
    cfg.pointers &= ~(1u << i);
  }
  long size = btf__resolve_size(types, params[i].type);
  cfg.masks[i] = size > 0 && size < 8 ? (1ULL << (size * 8)) - 1 : ~0ULL;
 }
 int result = btf__resolve_type(types, proto->type);
 if (result > 0) cfg.result_pointer = btf_is_ptr(btf__type_by_id(types, result));
 long result_size = proto->type ? btf__resolve_size(types, proto->type) : 0;
 cfg.result_mask = !proto->type ? 0 : result_size > 0 && result_size < 8 ? (1ULL << (result_size * 8)) - 1 : ~0ULL;
 return cfg;
}
