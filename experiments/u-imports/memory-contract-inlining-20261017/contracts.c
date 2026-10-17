// SPDX-License-Identifier: GPL-2.0-only
// Load-only interface controls. No kernel data is read or written.
#ifndef TASK_BYTES
#error matching native opaque record size required
#endif
struct task_struct { unsigned char opaque[TASK_BYTES]; };
#define NN __attribute__((btf_decl_tag("arg:nonnull")))
#define T __attribute__((btf_decl_tag("arg:trusted")))
#define Q __attribute__((btf_decl_tag("arg:nullable")))
__attribute__((noinline)) unsigned leaf(struct task_struct *p NN) { return p ? 7 : 0; }
__attribute__((noinline)) unsigned forward(struct task_struct *p T Q) {
#if GUARDED
 if(!p)return 0;
#endif
 return leaf(p);
}
__attribute__((section("syscall"))) unsigned contract_entry(void *ctx) {
 struct task_struct *(*current)(void)=(void *)158;
 return forward(current());
}
char contract_license[] __attribute__((section("license")))="GPL";
