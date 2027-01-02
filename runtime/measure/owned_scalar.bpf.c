// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Verifier tests on program allocations, never existing Linux objects.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>

#ifndef CASE
#define CASE 0
#endif
#if CASE == 6 || CASE == 14 || CASE >= 19
#define OWNED
#elif CASE == 17
#define OWNED __attribute__((btf_decl_tag("owned_type:other")))
#elif CASE == 18
#define OWNED __attribute__((btf_decl_tag("owned_type:component"), btf_decl_tag("owned_type:other")))
#else
#define OWNED __attribute__((btf_decl_tag("owned_type:component")))
#endif
struct node { __u32 value; };
struct object {
 __u32 value;
 __u8 padding[4];
 struct node *pointer;
 __u64 array[4];
} OWNED;
struct union_object { union { __u64 scalar; struct node *pointer; } value; } OWNED;
struct lock_object { struct bpf_spin_lock lock; __u32 scalar; } OWNED;
extern void *bpf_obj_new_impl(__u64 local_type_id, void *meta) __ksym;
extern void bpf_obj_drop_impl(void *object, void *meta) __ksym;

SEC("syscall")
int control(void *ctx)
{
#if CASE == 10
 struct union_object *p = bpf_obj_new_impl(bpf_core_type_id_local(struct union_object), 0);
#elif CASE == 12 || CASE == 23
 struct lock_object *p = bpf_obj_new_impl(bpf_core_type_id_local(struct lock_object), 0);
#else
 struct object *p = bpf_obj_new_impl(bpf_core_type_id_local(struct object), 0);
#endif
 __u64 result = 0;
 if (!p) return 0;
#if CASE == 0
 p->value = 7;
 result = *(volatile __u32 *)&p->value;
#elif CASE == 1 || CASE == 6 || CASE == 17 || CASE == 18
 *(volatile __u64 *)p = 7;
 result = *(volatile __u64 *)p;
#elif CASE == 2 || CASE == 14
 __u32 index = bpf_get_prandom_u32() & 3;
 p->array[index] = 7;
 result = *(volatile __u64 *)&p->array[index];
#elif CASE == 3
 *(volatile __u8 *)&p->pointer = 7;
#elif CASE == 4
 *(volatile __u64 *)((char *)p + 4) = 7;
#elif CASE == 5
 *(volatile __u64 *)((char *)p + sizeof(*p)) = 7;
#elif CASE == 7
 p->pointer = 0;
 result = p->pointer != 0;
#elif CASE == 8
 bpf_obj_drop_impl(p, 0);
 return *(volatile __u32 *)&p->value;
#elif CASE == 9
 *(volatile __u64 *)((char *)p + 20) = 7;
 result = *(volatile __u64 *)((char *)p + 20);
#elif CASE == 10
 *(volatile __u64 *)p = 7;
#elif CASE == 11
 result = *(volatile __u64 *)((char *)p + 4);
#elif CASE == 12
 *(volatile __u64 *)p = 7;
#elif CASE == 13
 *(volatile __u64 *)((char *)p - 8) = 7;
#elif CASE == 15
 struct node *q = *(struct node *volatile *)&p->pointer;
 if (q) result = q->value;
#elif CASE == 16
 p->pointer = (void *)p;
#elif CASE == 19
 __u32 index = bpf_get_prandom_u32() & 3;
 p->array[0] = p->array[1] = p->array[2] = p->array[3] = 7;
 result = *(volatile __u64 *)&p->array[index];
#elif CASE == 20
 __u32 index = bpf_get_prandom_u32() & 7;
 result = *(volatile __u64 *)&p->array[index];
#elif CASE == 21
 __u32 index = bpf_get_prandom_u32() & 1;
 result = *(volatile __u64 *)((char *)p + 8 + index * 8);
#elif CASE == 22
 __u32 index = bpf_get_prandom_u32() & 3;
 bpf_obj_drop_impl(p, 0);
 return *(volatile __u64 *)&p->array[index];
#elif CASE == 23
 __u32 index = bpf_get_prandom_u32() & 1;
 result = *(volatile __u32 *)((char *)p + index * 4);
#elif CASE == 24
 __u32 index = bpf_get_prandom_u32() & 1;
 struct node *q = *(struct node *volatile *)((char *)p + 8 + index * 8);
 if (q) result = q->value;
#else
#error Unknown control
#endif
 bpf_obj_drop_impl(p, 0);
 return result;
}
char LICENSE[] SEC("license") = "GPL";
