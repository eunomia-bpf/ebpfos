// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Source has an allocation contract, but no owned-type annotation.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
struct object {
 __u32 value;
 __u8 padding[4];
 void *pointer;
};
extern void *bpf_obj_new_impl(__u64 local_type_id, void *meta) __ksym;
extern void bpf_obj_drop_impl(void *object, void *meta) __ksym;
static __attribute__((used,noinline,malloc,alloc_size(1)))
struct object *allocate(unsigned long bytes)
{
 if (bytes != sizeof(struct object)) return 0;
 return bpf_obj_new_impl(bpf_core_type_id_local(struct object), 0);
}
SEC("syscall") int control(void)
{
 struct object *p=allocate(sizeof(struct object));
 if (!p) return 0;
 *(volatile __u64 *)p=7;
 __u64 result=*(volatile __u64 *)p;
 bpf_obj_drop_impl(p,0);
 return result;
}
char LICENSE[] SEC("license")="GPL";
