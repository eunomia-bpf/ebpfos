/* SPDX-License-Identifier: GPL-2.0-only */
#include <bpf/native_types.h>
#include <assert.h>

static int prototype(struct btf *btf, int result, int arg, int count)
{
 int id = btf__add_func_proto(btf, result);
 assert(id > 0);
 for (int i = 0; i < count; i++) assert(!btf__add_func_param(btf, "arg", arg));
 return id;
}

int main(void)
{
 struct btf *btf = btf__new_empty();assert(btf);
 int integer = btf__add_int(btf, "int", 4, BTF_INT_SIGNED);
 int word = btf__add_int(btf, "long", 8, BTF_INT_SIGNED);
 int unsigned_word = btf__add_int(btf, "unsigned long", 8, 0);
 int opaque = btf__add_ptr(btf, 0);
 int meta = btf__add_struct(btf, "btf_struct_meta", 8);
 int pointer = btf__add_ptr(btf, meta);
 /* Original C carries metadata; public BPF omits it, while the retained
  * C prototype may express that same register as an opaque pointer.
  */
 int source = prototype(btf, opaque, pointer, 2);
 int retained = prototype(btf, opaque, opaque, 2);
 int public = prototype(btf, opaque, opaque, 1);
 assert(btf_native_scalar_proto_match(btf, source, btf, retained));
 assert(!btf_native_scalar_proto_match(btf, source, btf, public));
 int narrow = prototype(btf, integer, integer, 2);
 int wide = prototype(btf, word, word, 2);
 int unsigned_wide = prototype(btf, unsigned_word, unsigned_word, 2);
 assert(!btf_native_scalar_proto_match(btf, narrow, btf, wide));
 assert(!btf_native_scalar_proto_match(btf, wide, btf, unsigned_wide));
 assert(!btf_native_scalar_proto_match(btf, narrow, btf, source));
 int aggregate = prototype(btf, meta, meta, 2);
 assert(!btf_native_scalar_proto_match(btf, aggregate, btf, aggregate));
 int variadic = prototype(btf, integer, 0, 1);
 assert(!btf_native_scalar_proto_match(btf, variadic, btf, variadic));
 int void_result = prototype(btf, 0, integer, 1);
 assert(btf_native_scalar_proto_match(btf, void_result, btf, void_result));
 assert(!btf_native_scalar_proto_match(btf, void_result, btf, public));
 btf__free(btf);
 return 0;
}
