// SPDX-License-Identifier: GPL-2.0-only
// Construct test BTF metadata with libbpf; this fixture emits no program code.
#include <bpf/btf.h>
struct bpf_ebpfos_field_access;
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdio.h>

static int function(struct btf *btf, const char *name, int result,
                    const int *arguments, unsigned count)
{
  int proto = btf__add_func_proto(btf, result);
  if (proto <= 0) return -1;
  for (unsigned i = 0; i < count; ++i)
    if (btf__add_func_param(btf, "argument", arguments[i])) return -1;
  return btf__add_func(btf, name, BTF_FUNC_GLOBAL, proto);
}

int main(int argc, char **argv)
{
  if (argc != 2) return 2;
  struct btf *btf = btf__new_empty();
  if (!btf || libbpf_get_error(btf)) return 1;
  int word = btf__add_int(btf, "word", 8, 0);
  int half = btf__add_int(btf, "half", 4, 0);
  int byte = btf__add_int(btf, "byte", 1, 0);
  int word_ptr = btf__add_ptr(btf, word);
  int half_ptr = btf__add_ptr(btf, half);
  int byte_ptr = btf__add_ptr(btf, byte);
  int alias_ptr = btf__add_typedef(btf, "word_output", word_ptr);
  int void_ptr = btf__add_ptr(btf, 0);
  int const_void = btf__add_const(btf, 0);
  int qualified_ptr = btf__add_ptr(btf, const_void);
  int pointer_alias = btf__add_typedef(btf, "pointer_alias", qualified_ptr);
  int cpuid[] = {half, half, alias_ptr};
  int wrong_width[] = {word, half, word_ptr};
  int tagged[] = {pointer_alias, word, alias_ptr};
  int wrong_tagged[] = {word_ptr, word, alias_ptr};
  if (alias_ptr <= 0 ||
      function(btf, "cpuid", word, cpuid, 3) <= 0 ||
      function(btf, "wrong_leaf", word, wrong_width, 3) <= 0 ||
      function(btf, "timestamp", word, NULL, 0) <= 0 ||
      function(btf, "aux", word, &half_ptr, 1) <= 0 ||
      function(btf, "success", word, &byte_ptr, 1) <= 0 ||
      function(btf, "irq", 0, &word_ptr, 1) <= 0 ||
      function(btf, "address", word, &word, 1) <= 0 ||
      function(btf, "short_return", half, NULL, 0) <= 0 ||
      function(btf, "tagged_parts", void_ptr, tagged, 3) <= 0 ||
      function(btf, "typed_tagged_parts", void_ptr, wrong_tagged, 3) <= 0 ||
      function(btf, "scalar_tagged_result", word, tagged, 3) <= 0) return 1;
  __u32 size;
  const void *data = btf__raw_data(btf, &size);
  FILE *file = fopen(argv[1], "wb");
  if (!data || !file) return 1;
  int rc = fwrite(data, 1, size, file) != size;
  if (fclose(file)) rc = 1;
  btf__free(btf);
  return rc;
}
