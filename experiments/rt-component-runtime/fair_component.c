/* SPDX-License-Identifier: GPL-2.0-only */
#include "fair_component.h"
extern u64 RT_FAIR_AVERAGE(struct cfs_rq *);
extern int RT_FAIR_ELIGIBLE(struct cfs_rq *,u64);
_Static_assert(sizeof(struct cfs_rq)==SOURCE_SIZE_cfs_rq,"source rq extent");
_Static_assert(sizeof(struct sched_entity)==SOURCE_SIZE_sched_entity,"source entity extent");
#ifdef RT_FAIR_LAYOUT
#include "fair_layout_types.h"
#if RT_FAIR_VARIANT==2
#define RT_FAIR_OWNED rt_fair_layout_new.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_fair_record_v2 rt_fair_layout_new __attribute__((section(".data.fair.new")))={.state={.marker=0x46414952}};
#endif
#else
#define RT_FAIR_OWNED rt_fair_layout_old.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_fair_record rt_fair_layout_old __attribute__((section(".data.fair.old")))={.state={.marker=0x46414952}};
#endif
#endif
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
volatile struct rt_fair_hold rt_fair_hold __attribute__((section(".data.fair.hold")))={0};
#endif
#else
#define RT_FAIR_OWNED rt_fair_owned
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_FAIR_VARIANT==2
extern struct rt_fair_storage rt_fair_owned;
extern volatile struct rt_fair_hold rt_fair_hold;
#else
struct rt_fair_storage rt_fair_owned __attribute__((section(".data.fair")))={.marker=0x46414952};
volatile struct rt_fair_hold rt_fair_hold __attribute__((section(".data.fair.hold")))={0};
#endif
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_fair_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define wait_loop rt_fair_native_loop
#else
static long (*wait_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long await_return(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_fair_hold.stop,0,0))return 1;
 return 0;
}
static void snapshot(void)
{
 struct cfs_rq *rq=&RT_FAIR_OWNED.rq;struct sched_entity *entity=&RT_FAIR_OWNED.entity;
 struct rt_fair_view *v=&RT_FAIR_OWNED.view;
 v->zero=rq->zero_vruntime;v->weight=rq->sum_weight;v->weighted=rq->sum_w_vruntime;v->shift=rq->sum_shift;
 v->current=!rq->curr?0:rq->curr==entity?1:99;
 v->current_vruntime=entity->vruntime;v->current_weight=entity->load.weight;v->on_rq=entity->on_rq;
}
static void reset(unsigned pattern,u64 base)
{
 struct cfs_rq *rq=&RT_FAIR_OWNED.rq;struct sched_entity *se=&RT_FAIR_OWNED.entity;
 rq->zero_vruntime=base;rq->sum_shift=0;rq->sum_weight=5;rq->sum_w_vruntime=31;
 rq->curr=0;se->load.weight=17;se->on_rq=1;se->vruntime=base+13;
 switch(pattern){
 case 0:rq->sum_weight=0;rq->sum_w_vruntime=0;break;
 case 1:break;
 case 2:rq->sum_w_vruntime=-31;break;
 case 3:rq->curr=se;se->on_rq=0;break;
 case 4:rq->curr=se;rq->sum_weight=0;rq->sum_w_vruntime=0;break;
 case 5:rq->curr=se;rq->sum_weight=9;rq->sum_w_vruntime=-127;break;
 case 6:rq->curr=se;rq->sum_weight=9;se->load.weight=1;rq->sum_shift=7;break;
 case 7:rq->curr=se;rq->sum_weight=1024;se->load.weight=1UL<<20;rq->sum_shift=10;break;
 }
 ++RT_FAIR_OWNED.view.batches;
}
__attribute__((section("syscall"),used)) int rt_fair_entry(struct rt_fair_request *request)
{
 const unsigned pattern=request->pattern;const u64 probe=request->probe;const s64 feed=request->feed;
 if(pattern>7 || feed < -64 || feed>64)return -22;
 if(request->reset)reset(pattern,request->base);
 if(RT_FAIR_OWNED.rq.sum_weight)RT_FAIR_OWNED.rq.sum_w_vruntime+=feed;
 request->before=RT_FAIR_VARIANT;RT_FAIR_OWNED.view.probe=probe;
 RT_FAIR_OWNED.view.average=RT_FAIR_AVERAGE(&RT_FAIR_OWNED.rq);
 ++RT_FAIR_OWNED.view.calls;snapshot();
 if(request->hold){
  __sync_val_compare_and_swap(&rt_fair_hold.entered,0,1);wait_loop(8388608,await_return,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_fair_hold.stop,0,0)){rt_fair_hold.timed_out=1;return -110;}
 }
 RT_FAIR_OWNED.view.eligible=RT_FAIR_ELIGIBLE(&RT_FAIR_OWNED.rq,probe);
 ++RT_FAIR_OWNED.view.calls;snapshot();request->result=RT_FAIR_OWNED.view;
 request->after=RT_FAIR_VARIANT;return 0;
}
char rt_fair_license[] __attribute__((section("license"),used))="GPL";
