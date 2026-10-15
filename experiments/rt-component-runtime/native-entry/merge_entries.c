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

#ifdef RT_ANON_MEMBER
#include "anon_data.h"
struct anon_observation anon __attribute__((section(".data.anon")))={0};
const volatile unsigned long long anon_tids[8] __attribute__((section(".data.anon_setting")))={0};
const volatile unsigned long long anon_signal_masks[8] __attribute__((section(".data.anon_signals")))={0};
volatile struct anon_release anon_release_trace[8] __attribute__((section(".data.anon_trace")))={0};
struct anon_side {unsigned long long entered,completed,zero,nonzero;};
static struct anon_side anon_sides[2] __attribute__((section(".data.anon_sides")))={0};
unsigned rt_anon_enter(struct vma_merge_struct *vmg,_Bool next)
{
 (void)vmg;RECORD_BUSYBOX(anon);__sync_fetch_and_add(&anon.entered,1);__sync_fetch_and_add(&anon_sides[next?1:0].entered,1);return rt_anon_hold();
}
void rt_anon_exit(struct vma_merge_struct *vmg,_Bool next,_Bool result,unsigned held)
{
 (void)vmg;struct anon_side *side=&anon_sides[next?1:0];if(result){__sync_fetch_and_add(&anon.nonzero,1);__sync_fetch_and_add(&side->nonzero,1);}else{__sync_fetch_and_add(&anon.zero,1);__sync_fetch_and_add(&side->zero,1);}__sync_fetch_and_add(&side->completed,1);
 if(held){anon.last=RT_VERSION;__sync_fetch_and_add(&anon.held_completed,1);}__sync_fetch_and_add(&anon.completed,1);
}
__attribute__((section("fentry/is_mergeable_anon_vma"),used)) long rt_anon_native_enter(unsigned long long *ctx)
{
 if((unsigned char)ctx[1])return 0;RECORD_BUSYBOX(anon);__sync_fetch_and_add(&anon.entered,1);__sync_fetch_and_add(&anon_sides[0].entered,1);return 0;
}
__attribute__((section("fexit/is_mergeable_anon_vma"),used)) long rt_anon_native_exit(unsigned long long *ctx)
{
 // Native Boolean results occupy a byte, not the complete return register.
 if((unsigned char)ctx[1])return 0;struct anon_side *side=&anon_sides[0];if((unsigned char)ctx[2]){__sync_fetch_and_add(&anon.nonzero,1);__sync_fetch_and_add(&side->nonzero,1);}else{__sync_fetch_and_add(&anon.zero,1);__sync_fetch_and_add(&side->zero,1);}__sync_fetch_and_add(&side->completed,1);__sync_fetch_and_add(&anon.completed,1);return 0;
}
#endif
