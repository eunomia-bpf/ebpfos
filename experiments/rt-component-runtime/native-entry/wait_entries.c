/* SPDX-License-Identifier: GPL-2.0-only */
#include "wait_types.h"
#ifndef RT_VERSION
#define RT_VERSION 1
#endif
struct observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work,busybox;};
static struct observation wait_calls __attribute__((section(".data.wait")))={0};
static const volatile unsigned long long wait_tids[8] __attribute__((section(".data.wait_setting")))={0};
static const volatile unsigned long long wait_signal_masks[8] __attribute__((section(".data.wait_signals")))={0};
struct release_trace {unsigned long long mask,pending,task,parent,launcher,progress,seen,cpu,parent_cpu;};
static volatile struct release_trace wait_release_trace[8] __attribute__((section(".data.wait_trace")))={0};
static unsigned held_bits __attribute__((section(".data.wait_held")))=0;
static unsigned (*current_cpu)(void)=(void *)8;
static long (*get_comm)(void *,unsigned)=(void *)16;
static struct task_struct *(*current_task)(void)=(void *)158;
static unsigned long long (*task_id)(void)=(void *)14;
static long (*loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
extern _Bool pid_child_should_wake(struct wait_opts *,struct task_struct *);
static long delay(unsigned index,void *unused)
{
 (void)index;(void)unused;
 // An independent waiter owns this child. Its parent is the controller.
 // Each trial sets a blocked signal bit in that independent observer.
 unsigned tid=(unsigned)task_id();unsigned long long mask=0;unsigned slot=8;
 for(unsigned i=0;i<8;++i)if(wait_tids[i]==tid){mask=wait_signal_masks[i];slot=i;break;}
 if(slot>=8)return 1;
 struct task_struct *task=current_task();
 if(task){struct task_struct *parent=task->real_parent;if(parent){struct task_struct *launcher=parent->real_parent;if(launcher){struct signal_struct *signal=launcher->signal;if(signal){unsigned long long pending=signal->shared_pending.signal.sig[0];if(!(index%1024)||(pending&mask)){wait_release_trace[slot].mask=mask;wait_release_trace[slot].pending=pending;wait_release_trace[slot].task=task->pid;wait_release_trace[slot].parent=parent->pid;wait_release_trace[slot].launcher=launcher->pid;wait_release_trace[slot].cpu=current_cpu();wait_release_trace[slot].parent_cpu=parent->thread_info.cpu;}if(pending&mask){wait_release_trace[slot].seen=1;return 1;}}}}}
 for(unsigned i=0;i<16;++i)__sync_fetch_and_add(&wait_calls.work,1);return 0;
}
__attribute__((section("fentry/pid_child_should_wake"),used)) long rt_wait(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(!__builtin_memcmp(comm,"busybox",8))__sync_fetch_and_add(&wait_calls.busybox,1);
 __sync_fetch_and_add(&wait_calls.entered,1);unsigned tid=(unsigned)task_id();int held=0;unsigned slot=8;
 for(unsigned i=0;i<8;++i)if(wait_tids[i]==tid){slot=i;unsigned bit=1U<<i;held=!(__sync_fetch_and_or(&held_bits,bit)&bit);break;}
 if(held){wait_calls.first=RT_VERSION;__sync_fetch_and_add(&wait_calls.held_entered,1);long progress=loop(8388608,delay,(void *)0,0);if(slot<8)wait_release_trace[slot].progress=progress;if(progress<0||progress>=8388608)__sync_fetch_and_add(&wait_calls.bad,1);}
 int result=pid_child_should_wake((struct wait_opts *)ctx[0],(struct task_struct *)ctx[1]);
 if(held){wait_calls.last=RT_VERSION;__sync_fetch_and_add(&wait_calls.held_completed,1);}
 if(result)__sync_fetch_and_add(&wait_calls.nonzero,1);else __sync_fetch_and_add(&wait_calls.zero,1);
 __sync_fetch_and_add(&wait_calls.completed,1);return result;
}
char wait_license[] __attribute__((section("license"),used))="GPL";
