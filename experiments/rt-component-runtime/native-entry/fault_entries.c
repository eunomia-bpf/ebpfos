/* SPDX-License-Identifier: GPL-2.0-only */
#include "fault_types.h"
#include "fault_cases.h"
#ifndef RT_VERSION
#define RT_VERSION 1
#endif
struct observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work,busybox;};
static struct observation fault __attribute__((section(".data.fault")))={0};
static struct fault_results fault_results __attribute__((section(".data.fault_results")))={0};
static const volatile unsigned long long fault_tids[8] __attribute__((section(".data.fault_setting")))={0};
static const volatile unsigned long long fault_signal_masks[8] __attribute__((section(".data.fault_signals")))={0};
struct release_trace {unsigned long long mask,pending,task,parent,progress,seen,cpu;};
static volatile struct release_trace fault_release_trace[8] __attribute__((section(".data.fault_trace")))={0};
static unsigned held_bits __attribute__((section(".data.fault_held")))=0;
static unsigned (*current_cpu)(void)=(void *)8;
static long (*get_comm)(void *,unsigned)=(void *)16;
static struct task_struct *(*current_task)(void)=(void *)158;
static unsigned long long (*task_id)(void)=(void *)14;
static long (*loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
extern _Bool fault_in_kernel_space(unsigned long);
static void record(unsigned long long address,long result,unsigned long long word)
{
 for(unsigned i=0;i<RT_FAULT_CASES;++i)if(address==fault_addresses[i]){
  if(result)__sync_fetch_and_add(&fault_results.nonzero[i],1);
  else __sync_fetch_and_add(&fault_results.zero[i],1);
  fault_results.words[i]=word;
 }
}
static long delay(unsigned index,void *unused)
{
 (void)unused;unsigned tid=(unsigned)task_id();unsigned slot=8;
 for(unsigned i=0;i<8;++i)if(fault_tids[i]==tid){slot=i;break;}
 if(slot>=8)return 1;
 struct task_struct *task=current_task();
 if(task){struct task_struct *parent=task->real_parent;if(parent){struct signal_struct *signal=parent->signal;if(signal){
  unsigned long long pending=signal->shared_pending.signal.sig[0],mask=fault_signal_masks[slot];
  if(!(index%1024)||(pending&mask)){fault_release_trace[slot].mask=mask;fault_release_trace[slot].pending=pending;fault_release_trace[slot].task=task->pid;fault_release_trace[slot].parent=parent->pid;fault_release_trace[slot].cpu=current_cpu();}
  if(pending&mask){fault_release_trace[slot].seen=1;return 1;}
 }}}
 for(unsigned i=0;i<16;++i)__sync_fetch_and_add(&fault.work,1);return 0;
}
__attribute__((section("fentry/fault_in_kernel_space"),used)) long rt_fault(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(!__builtin_memcmp(comm,"busybox",8))__sync_fetch_and_add(&fault.busybox,1);
 __sync_fetch_and_add(&fault.entered,1);unsigned tid=(unsigned)task_id();int held=0;unsigned slot=8;
 for(unsigned i=0;i<8;++i)if(fault_tids[i]==tid){slot=i;unsigned bit=1U<<i;held=!(__sync_fetch_and_or(&held_bits,bit)&bit);break;}
 if(held){fault.first=RT_VERSION;__sync_fetch_and_add(&fault.held_entered,1);long progress=loop(8388608,delay,(void *)0,0);if(slot<8)fault_release_trace[slot].progress=progress;if(progress<0||progress>=8388608)__sync_fetch_and_add(&fault.bad,1);}
 int result=fault_in_kernel_space(ctx[0]);record(ctx[0],result,(unsigned)result);
 if(held){fault.last=RT_VERSION;__sync_fetch_and_add(&fault.held_completed,1);}
 if(result)__sync_fetch_and_add(&fault.nonzero,1);else __sync_fetch_and_add(&fault.zero,1);
 __sync_fetch_and_add(&fault.completed,1);return result;
}
/* Only the separate native guest attaches this return observer. */
__attribute__((section("fexit/fault_in_kernel_space"),used)) long rt_fault_observe(unsigned long long *ctx)
{record(ctx[0],(unsigned char)ctx[1],ctx[1]);return 0;}
char fault_license[] __attribute__((section("license"),used))="GPL";
