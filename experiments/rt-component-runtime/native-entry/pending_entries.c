/* SPDX-License-Identifier: GPL-2.0-only */
#include "pending_types.h"
#include "pending_data.h"
struct pending_observation pending __attribute__((section(".data.pending")))={0};
#ifdef RT_PENDING_LINK
const volatile unsigned long long pending_tids[8] __attribute__((section(".data.pending_setting")))={0};
const volatile unsigned long long pending_signal_masks[8] __attribute__((section(".data.pending_signals")))={0};
volatile struct pending_release pending_release_trace[8] __attribute__((section(".data.pending_trace")))={0};
#endif
struct pending_kinds {unsigned long long true_flag_checked,false_flag_set;};
static struct pending_kinds pending_kinds __attribute__((section(".data.pending_kinds")))={0};
static void record_result(struct task_struct *task,int result){unsigned long flags=task->thread_info.flags;if(result){__sync_fetch_and_add(&pending_kinds.true_flag_checked,1);if(!(flags&2))__sync_fetch_and_add(&pending.bad,1);}else if(flags&2)__sync_fetch_and_add(&pending_kinds.false_flag_set,1);}
static long (*get_comm)(void *,unsigned)=(void *)16;
extern _Bool recalc_sigpending_tsk(struct task_struct *);
__attribute__((section("fentry/recalc_sigpending_tsk"),used)) long long rt_pending(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(!__builtin_memcmp(comm,"busybox",8))__sync_fetch_and_add(&pending.busybox,1);
 __sync_fetch_and_add(&pending.entered,1);
#ifdef RT_PENDING_LINK
 int held=rt_pending_hold();
#endif
 long long value=recalc_sigpending_tsk((struct task_struct *)ctx[0]);record_result((struct task_struct *)ctx[0],value);
#ifdef RT_PENDING_LINK
 if(held){pending.last=RT_VERSION;__sync_fetch_and_add(&pending.held_completed,1);}
#endif
 if(value)__sync_fetch_and_add(&pending.nonzero,1);else __sync_fetch_and_add(&pending.zero,1);
 __sync_fetch_and_add(&pending.completed,1);return value;
}
/* Native-only read-only observer; no replacement in the oracle guest. */
__attribute__((section("fexit/recalc_sigpending_tsk"),used)) long rt_pending_observe(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(!__builtin_memcmp(comm,"busybox",8))__sync_fetch_and_add(&pending.busybox,1);
 __sync_fetch_and_add(&pending.entered,1);record_result((struct task_struct *)ctx[0],(unsigned char)ctx[1]);if((unsigned char)ctx[1])__sync_fetch_and_add(&pending.nonzero,1);else __sync_fetch_and_add(&pending.zero,1);__sync_fetch_and_add(&pending.completed,1);return 0;
}
/* Admission only: transport never invokes this entry outside the source lock. */
static struct task_struct *(*current_task)(void)=(void *)158;
__attribute__((section("syscall"),used)) int rt_pending_private(void *unused)
{(void)unused;return recalc_sigpending_tsk(current_task());}
char pending_license[] __attribute__((section("license"),used))="GPL";
