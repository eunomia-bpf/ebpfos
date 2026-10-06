// SPDX-License-Identifier: GPL-2.0-only
// Exercise field storage independently of a native function's body proof.
#define main authority_main
#include "../../tools/componentizer/imports/cut_authority.cpp"
#undef main
#include <cassert>

int main() {
  btf *types = btf__new_empty();
  assert(!libbpf_get_error(types));
  int integer = btf__add_int(types, "unsigned", 4, 0);
  int pointer = btf__add_ptr(types, integer);
  int mixed = btf__add_struct(types, "mixed", 16);
  assert(btf__add_field(types, "scalar", integer, 0, 0) == 0);
  assert(btf__add_field(types, "reference", pointer, 64, 0) == 0);
  assert(scalar_storage(types, mixed, 0, 4));
  assert(!scalar_storage(types, mixed, 8, 8));
  assert(!scalar_storage(types, mixed, 4, 8));
  int overlap = btf__add_union(types, "overlap", 8);
  assert(btf__add_field(types, "scalar", integer, 0, 0) == 0);
  assert(btf__add_field(types, "reference", pointer, 0, 0) == 0);
  assert(!scalar_storage(types, overlap, 0, 4));
  int volatile_integer = btf__add_volatile(types, integer);
  assert(!scalar_storage(types, volatile_integer, 0, 4));
  int array = btf__add_array(types, integer, integer, 4);
  assert(scalar_storage(types, array, 2, 8));
  int nested = btf__add_struct(types, "nested", 32);
  assert(btf__add_field(types, "objects", mixed, 64, 0) == 0);
  assert(scalar_storage(types, nested, 8, 4));
  assert(!scalar_storage(types, nested, 16, 8));
  btf__free(types);
}
