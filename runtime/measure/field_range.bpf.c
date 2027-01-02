// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Contract consumers run only on newly allocated test objects.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#ifndef CASE
#define CASE 0
#endif
#if CASE == 1
#define RANGE
#elif CASE == 12
#define RANGE __attribute__((btf_decl_tag("field:umax:bad")))
#else
#define RANGE __attribute__((btf_decl_tag("field:umax:7")))
#endif
struct plain { __u8 bytes[2048]; } __attribute__((btf_decl_tag("owned_type:component")));
struct cell { __u32 limit RANGE; __u32 pad; };
struct object {
 __u32 limit RANGE;
 __u32 pad;
 __u32 array[8];
 struct cell child;
} __attribute__((btf_decl_tag("owned_type:component")));
extern void *bpf_obj_new_impl(__u64 local_type_id, void *meta) __ksym;
extern void bpf_obj_drop_impl(void *object, void *meta) __ksym;
SEC("syscall") int control(void *ctx)
{
#if CASE == 13
 struct plain *q=bpf_obj_new_impl(bpf_core_type_id_local(struct plain),0);
 if (!q) return 0;
 *(volatile __u64 *)&q->bytes[2040]=7;
 __u32 value=*(volatile __u64 *)&q->bytes[2040];
 bpf_obj_drop_impl(q,0);
 return value;
#else
 struct object *p=bpf_obj_new_impl(bpf_core_type_id_local(struct object),0);
 __u32 result=0;
 if (!p) return 0;
#if CASE == 2
 p->limit=8;
#elif CASE == 3
 *(volatile __u8 *)&p->limit=7;
#elif CASE == 4
 *(volatile __u64 *)p=7;
#elif CASE == 5
 __sync_fetch_and_add(&p->limit,1);
#elif CASE == 6
 bpf_probe_read_kernel(&p->limit,4,p->array);
#elif CASE == 9
 *(volatile __u8 *)&p->limit=bpf_get_prandom_u32() & 256;
#elif CASE == 10
 p->child.limit=8;
#elif CASE == 11
 *(volatile __u64 *)&p->child=0;
#else
#if CASE == 8
 p->limit=bpf_get_prandom_u32() & 7;
#else
 p->limit=7;
#endif
 __u32 n=*(volatile __u32 *)&p->limit;
 result=*(volatile __u32 *)&p->array[n];
#pragma clang loop unroll(disable)
 for (__u32 i=0;i<n;++i) result+=*(volatile __u32 *)&p->pad+1;
#endif
 bpf_obj_drop_impl(p,0);
 return result;
#endif
}
char LICENSE[] SEC("license")="GPL";
