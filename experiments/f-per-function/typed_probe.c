// SPDX-License-Identifier: GPL-2.0
// Diagnostic fixture for generic BTF argument propagation in unit_pass.cpp.
#define SEC(name) __attribute__((section(name), used))
#define __arena __attribute__((address_space(1)))
#define __arg_ctx __attribute__((btf_decl_tag("arg:ctx")))
struct __sk_buff { unsigned int len; };

__attribute__((noinline)) int f_arena(int __arena *value)
{
    return value != 0;
}

__attribute__((noinline)) int f_ctx(struct __sk_buff *ctx __arg_ctx)
{
    return ctx->len;
}

char f_typed_license[] SEC("license") = "GPL";
