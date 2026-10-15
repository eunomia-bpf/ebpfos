/* SPDX-License-Identifier: GPL-2.0-only */
#include "wait_types.h"
#include "anon_data.h"
static unsigned held_bits __attribute__((section(".data.anon_held")))=0;
static unsigned (*current_cpu)(void)=(void *)8;
static struct task_struct *(*current_task)(void)=(void *)158;
static unsigned long long (*task_id)(void)=(void *)14;
static long (*loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
static long delay(unsigned index,void *unused)
{
 (void)unused;unsigned tid=(unsigned)task_id();unsigned slot=8;
 for(unsigned i=0;i<8;++i)if(anon_tids[i]==tid){slot=i;break;}
 if(slot>=8)return 1;
 struct task_struct *task=current_task();
 if(task){struct task_struct *parent=task->real_parent;if(parent){struct signal_struct *signal=parent->signal;if(signal){
  unsigned long long pending=signal->shared_pending.signal.sig[0],mask=anon_signal_masks[slot];
  if(!(index%1024)||(pending&mask)){anon_release_trace[slot].mask=mask;anon_release_trace[slot].pending=pending;anon_release_trace[slot].task=task->pid;anon_release_trace[slot].parent=parent->pid;anon_release_trace[slot].cpu=current_cpu();}
  if(pending&mask){anon_release_trace[slot].seen=1;return 1;}
 }}}
 for(unsigned i=0;i<16;++i)__sync_fetch_and_add(&anon.work,1);return 0;
}
int rt_anon_hold(void)
{
 unsigned tid=(unsigned)task_id();int held=0;unsigned slot=8;
 for(unsigned i=0;i<8;++i)if(anon_tids[i]==tid){slot=i;unsigned bit=1U<<i;held=!(__sync_fetch_and_or(&held_bits,bit)&bit);break;}
 if(held){anon.first=RT_VERSION;__sync_fetch_and_add(&anon.held_entered,1);long progress=loop(8388608,delay,(void *)0,0);if(slot<8)anon_release_trace[slot].progress=progress;if(progress<0||progress>=8388608)__sync_fetch_and_add(&anon.bad,1);}
 return held;
}
