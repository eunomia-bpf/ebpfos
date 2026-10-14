/* SPDX-License-Identifier: GPL-2.0-only */
#include "loadavg_component.h"
extern void RT_LOADAVG_GLOBAL(void);
extern void RT_LOADAVG_TICK(struct rq *);
#ifdef RT_LOADAVG_LAYOUT
#include "loadavg_layout_types.h"
#if RT_LOADAVG_VARIANT==2
#define rt_loadavg_owned rt_loadavg_layout_new.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_loadavg_record_v2 rt_loadavg_layout_new __attribute__((section(".data.loadavg.new")))={.state={.marker=0x4c4f4144}};
#endif
#else
#define rt_loadavg_owned rt_loadavg_layout_old.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_loadavg_record rt_loadavg_layout_old __attribute__((section(".data.loadavg.old")))={.state={.marker=0x4c4f4144}};
#endif
#endif
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
volatile struct rt_loadavg_hold rt_loadavg_hold __attribute__((section(".data.loadavg.hold")))={0};
#endif
#else
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_LOADAVG_VARIANT==2
extern struct rt_loadavg_storage rt_loadavg_owned;
extern volatile struct rt_loadavg_hold rt_loadavg_hold;
#else
struct rt_loadavg_storage rt_loadavg_owned __attribute__((section(".data.loadavg")))={.marker=0x4c4f4144};
volatile struct rt_loadavg_hold rt_loadavg_hold __attribute__((section(".data.loadavg.hold")))={0};
#endif
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_loadavg_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define wait_loop rt_loadavg_native_loop
#else
static long (*wait_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long await_return(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_loadavg_hold.stop,0,0))return 1;
 return 0;
}
static void snapshot(void)
{
 struct rt_loadavg_view *v=&rt_loadavg_owned.view;struct rq *r=&rt_loadavg_owned.rq;
 v->clock=jiffies_64;v->global_update=calc_load_update;v->tasks=calc_load_tasks.counter;
 v->running=r->nr_running;v->uninterruptible=r->nr_uninterruptible;v->local_update=r->calc_load_update;v->local_active=r->calc_load_active;
 v->load1=avenrun[0];v->load5=avenrun[1];v->load15=avenrun[2];
}
static void reset(unsigned pattern,unsigned long long base)
{
 struct rq *r=&rt_loadavg_owned.rq;
 r->calc_load_update=base+((pattern&1)?1:0);r->calc_load_active=(pattern&8)?20:0;r->nr_uninterruptible=(pattern&4)?-19:5;
 calc_load_update=base+((pattern&2)?5:0);calc_load_tasks.counter=(pattern&4)?-7:11;
 avenrun[0]=base&4095;avenrun[1]=(base>>4)&2047;avenrun[2]=pattern*97;
 ++rt_loadavg_owned.view.batches;
}
__attribute__((section("syscall"),used)) int rt_loadavg_entry(struct rt_loadavg_request *request)
{
 if(request->pattern>15 || request->feed < -64 || request->feed>64 || request->probe>3)return -22;
 if(request->reset)reset(request->pattern,request->base);
 struct rq *r=&rt_loadavg_owned.rq;
 jiffies_64=request->base+request->probe*1251;
 r->nr_running=(request->probe*7+request->pattern+13)%31;r->nr_uninterruptible+=request->feed;
 request->before=RT_LOADAVG_VARIANT;
 RT_LOADAVG_TICK(r);++rt_loadavg_owned.view.calls;snapshot();
 if(request->hold){__sync_val_compare_and_swap(&rt_loadavg_hold.entered,0,1);wait_loop(8388608,await_return,(void *)0,0);if(!__sync_val_compare_and_swap(&rt_loadavg_hold.stop,0,0)){rt_loadavg_hold.timed_out=1;return -110;}}
 RT_LOADAVG_GLOBAL();++rt_loadavg_owned.view.calls;snapshot();
 RT_LOADAVG_GLOBAL();++rt_loadavg_owned.view.calls;snapshot();
 request->result=rt_loadavg_owned.view;request->after=RT_LOADAVG_VARIANT;return 0;
}
char rt_loadavg_license[] __attribute__((section("license"),used))="GPL";
