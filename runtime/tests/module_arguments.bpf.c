// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#define PC_ENTRY __attribute__((noinline))
#define PC_ARGUMENT __attribute__((btf_decl_tag("arg:untrusted")))
#include "pointer_core_functions.h"
#define TRUSTED __attribute__((btf_decl_tag("arg:trusted")))
#define NULLABLE __attribute__((btf_decl_tag("arg:nullable")))
#ifdef WRONG_MODULE_TYPE
__attribute__((noinline)) pc_word module_trusted_read(const struct pc_cookie *p TRUSTED)
{return p->magic;}
#else
__attribute__((noinline)) pc_word module_trusted_read(const struct pc_object *p TRUSTED)
{return p->value;}
#endif
__attribute__((noinline)) pc_word module_nullable(const struct pc_object *p TRUSTED NULLABLE)
{
 if(!p)return 0;
#ifdef WRONG_MODULE_TYPE
 return module_trusted_read((const struct pc_cookie *)p);
#else
 return module_trusted_read(p);
#endif
}
SEC("syscall") int module_arguments(void *ctx)
{
 (void)ctx;
 const struct pc_object *volatile pointer=(void *)0;
 return module_nullable(pointer)+rt_pointer_core(pointer,64);
}
char LICENSE[] SEC("license")="GPL";
