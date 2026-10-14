/* SPDX-License-Identifier: GPL-2.0-only */
#include "signal_component.h"
extern _Bool RT_SIGNAL_PENDING(struct task_struct *);
extern _Bool RT_SIGNAL_WAKE(struct wait_opts *,struct task_struct *);
#ifdef RT_SIGNAL_LAYOUT
#include "signal_layout_types.h"
#if RT_SIGNAL_VARIANT==2
#define rt_signal_owned rt_signal_layout_new.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_signal_record_v2 rt_signal_layout_new __attribute__((section(".data.signal.new")))={.state={.marker=0x53494732}};
#endif
#else
#define rt_signal_owned rt_signal_layout_old.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_signal_record rt_signal_layout_old __attribute__((section(".data.signal.old")))={.state={.marker=0x53494732}};
#endif
#endif
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
volatile struct rt_signal_hold rt_signal_hold __attribute__((section(".data.signal.hold")))={0};
#endif
#else
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_SIGNAL_VARIANT==2
extern struct rt_signal_storage rt_signal_owned;
extern volatile struct rt_signal_hold rt_signal_hold;
#else
struct rt_signal_storage rt_signal_owned __attribute__((section(".data.signal")))={.marker=0x53494732};
volatile struct rt_signal_hold rt_signal_hold __attribute__((section(".data.signal.hold")))={0};
#endif
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_signal_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define wait_loop rt_signal_native_loop
#else
static long (*wait_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long await_return(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_signal_hold.stop,0,0))return 1;
 return 0;
}
static void snapshot(void)
{
 struct rt_signal_view *v=&rt_signal_owned.view;
 v->flags=rt_signal_owned.task.thread_info.flags;v->jobctl=rt_signal_owned.task.jobctl;
 v->blocked=rt_signal_owned.task.blocked.sig[0];v->local=rt_signal_owned.task.pending.signal.sig[0];
 v->shared=rt_signal_owned.signal.shared_pending.signal.sig[0];
 v->type=rt_signal_owned.wait.wo_type;v->wait_flags=(unsigned)rt_signal_owned.wait.wo_flags;
}
__attribute__((section("syscall"),used)) int rt_signal_entry(struct rt_signal_request *request)
{
 if(request->pattern>31 || request->feed < -64 || request->feed>64 || request->probe>4)return -22;
 struct rt_signal_storage *s=&rt_signal_owned;
 if(request->reset){s->task.thread_info.flags=((request->base^((unsigned long long)request->feed<<32))&~2UL)|((request->pattern&16)?2:0);++s->view.batches;}
 s->task.signal=&s->signal;s->task.parent=&s->parent;s->task.thread_pid=&s->pids[request->probe&1];
 for(unsigned i=0;i<4;++i)s->signal.pids[i]=&s->pids[i&1];
 s->wait.wo_type=(enum pid_type)request->probe;s->wait.wo_flags=(request->pattern&16)?0x20000000:0;
 s->wait.wo_pid=&s->pids[(request->pattern&2)?0:1];
 s->wait.child_wait.private=(request->pattern&4)?&s->parent:(request->pattern&8)?(void *)0:&s->task;
 s->task.jobctl=(request->pattern&1)?10092544UL:(1UL<<60);
 s->task.blocked.sig[0]=(request->pattern&8)?~0UL:0;
 s->task.pending.signal.sig[0]=(request->pattern&2)?request->base:0;
 s->signal.shared_pending.signal.sig[0]=(request->pattern&4)?request->base^0xa55aa55aa55aa55aULL:0;
 request->before=RT_SIGNAL_VARIANT;
 s->view.first=RT_SIGNAL_PENDING(&s->task);++s->view.calls;snapshot();
 if(request->hold){__sync_val_compare_and_swap(&rt_signal_hold.entered,0,1);wait_loop(8388608,await_return,(void *)0,0);if(!__sync_val_compare_and_swap(&rt_signal_hold.stop,0,0)){rt_signal_hold.timed_out=1;return -110;}}
 s->view.wake=RT_SIGNAL_WAKE(&s->wait,&s->task);++s->view.calls;
 if(request->probe&1){s->task.jobctl=0;s->task.pending.signal.sig[0]=0;s->signal.shared_pending.signal.sig[0]=0;}
 s->view.last=RT_SIGNAL_PENDING(&s->task);++s->view.calls;snapshot();
 request->result=s->view;request->after=RT_SIGNAL_VARIANT;return 0;
}
char rt_signal_license[] __attribute__((section("license"),used))="GPL";
