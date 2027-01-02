// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <asm/types.h>
typedef __u16 __be16;
typedef __u32 __be32;
typedef __u32 __wsum;
#if CASE == 8
struct file_operations { __u32 fop_flags; };
#else
#include "native_types.h"
#endif
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
extern const struct file_operations generic_ro_fops __ksym;
extern const char hex_asc[17] __ksym;
#ifdef STORE_CONTROL
#define BODY __attribute__((__noinline__,optnone))
#endif
#include "typed_result_body.h"
#ifdef PROGRAM_ENTRY
SEC("syscall") int program(void *ctx)
{
#if CASE
 u_ops_result(1);return 0;
#else
 const struct file_operations *ops=u_ops_forward(1);
 return (ops && ops->fop_flags==generic_ro_fops.fop_flags && !u_ops_forward(0)) ? 7 : 0;
#endif
}
#elif defined(WRITE_CONTROL)
SEC("syscall") int program(void *ctx)
{
 struct file_operations *ops=(struct file_operations *)u_ops_forward(1);
 if(ops)ops->fop_flags=0;
 return 0;
}
#elif defined(NULL_CONTROL)
SEC("syscall") int program(void *ctx){return u_ops_forward(0)->fop_flags;}
#elif defined(CALL_CONTROL)
BODY void mutate(struct file_operations *ops __attribute__((btf_decl_tag("arg:trusted")))){ops->fop_flags=0;}
SEC("syscall") int program(void *ctx)
{
 struct file_operations *ops=(struct file_operations *)u_ops_forward(1);
 if(ops)mutate(ops);
 return 0;
}
#elif defined(STORE_CONTROL)
struct holder { const struct file_operations *ops; };
extern void *bpf_obj_new_impl(__u64 local_type_id,void *meta) __ksym;
extern void bpf_obj_drop_impl(void *object,void *meta) __ksym;
SEC("syscall") int program(void *ctx)
{
 struct holder *p=bpf_obj_new_impl(bpf_core_type_id_local(struct holder),0);
 if(!p)return 0;
 p->ops=u_ops_forward(1);
 bpf_obj_drop_impl(p,0);
 return 0;
}
#else
SEC("component/typed-result") int load_result(__u64 *ctx){u_ops_result(ctx[0]);return 0;}
#if CASE == 0
SEC("component/typed-forward") int load_forward(__u64 *ctx){u_ops_forward(ctx[0]);return 0;}
SEC("component/typed-flags") int load_flags(__u64 *ctx){return u_ops_flags(ctx[0]);}
#endif
#endif
char LICENSE[] SEC("license")="GPL";
