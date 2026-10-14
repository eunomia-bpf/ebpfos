/* SPDX-License-Identifier: GPL-2.0-only */
/* A separate source unit retains the VMA entry's own complete BTF graph. */
#include "merge_types.h"
struct observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work,busybox;};
static struct observation left __attribute__((section(".data.left")))={0};
static struct observation right __attribute__((section(".data.right")))={0};
static long (*get_comm)(void *,unsigned)=(void *)16;
#define RECORD_BUSYBOX(o) do {char comm[16]={0};get_comm(comm,16);if(__builtin_memcmp(comm,"busybox",8)==0)__sync_fetch_and_add(&(o).busybox,1);}while(0)
#ifdef RT_BUSYBOX_MERGE
extern _Bool can_vma_merge_left(struct vma_merge_struct *);
extern _Bool can_vma_merge_right(struct vma_merge_struct *,_Bool);
__attribute__((section("fentry/can_vma_merge_left"),used)) long rt_left(unsigned long long *ctx)
{
 RECORD_BUSYBOX(left);__sync_fetch_and_add(&left.entered,1);
 int r=can_vma_merge_left((struct vma_merge_struct *)ctx[0]);
 if(r)__sync_fetch_and_add(&left.nonzero,1);else __sync_fetch_and_add(&left.zero,1);
 __sync_fetch_and_add(&left.completed,1);return r;
}
__attribute__((section("fentry/can_vma_merge_right"),used)) long rt_right(unsigned long long *ctx)
{
 RECORD_BUSYBOX(right);__sync_fetch_and_add(&right.entered,1);
 int r=can_vma_merge_right((struct vma_merge_struct *)ctx[0],(_Bool)ctx[1]);
 if(r)__sync_fetch_and_add(&right.nonzero,1);else __sync_fetch_and_add(&right.zero,1);
 __sync_fetch_and_add(&right.completed,1);return r;
}
#endif
