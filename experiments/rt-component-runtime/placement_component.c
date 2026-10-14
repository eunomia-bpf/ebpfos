/* SPDX-License-Identifier: GPL-2.0-only */
#include "placement_component.h"
extern u64 RT_PLACEMENT_AVERAGE(struct cfs_rq *);
extern int RT_PLACEMENT_ELIGIBLE(struct cfs_rq *,u64);
extern void RT_PLACEMENT_PLACE(struct cfs_rq *,struct sched_entity *,int);
// Weak C definitions retain exact scalar declarations in standalone ELF BTF.
// Ordinary linking selects the original Linux strong definitions/initializers.
unsigned int RT_PLACEMENT_SLICE __attribute__((weak,section(".data")));
unsigned int RT_PLACEMENT_FEATURES __attribute__((weak,section(".data..read_mostly")));
_Static_assert(sizeof(struct cfs_rq)==SOURCE_SIZE_cfs_rq,"source rq extent");
_Static_assert(sizeof(struct sched_entity)==SOURCE_SIZE_sched_entity,"source entity extent");
#ifdef RT_PLACEMENT_LAYOUT
#include "placement_layout_types.h"
#if RT_PLACEMENT_VARIANT==2
#define RT_PLACEMENT_OWNED rt_placement_layout_new.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_placement_record_v2 rt_placement_layout_new __attribute__((section(".data.placement.new")))={.state={.marker=0x504c4143}};
#endif
#else
#define RT_PLACEMENT_OWNED rt_placement_layout_old.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_placement_record rt_placement_layout_old __attribute__((section(".data.placement.old")))={.state={.marker=0x504c4143}};
#endif
#endif
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
volatile struct rt_placement_hold rt_placement_hold __attribute__((section(".data.placement.hold")))={0};
#endif
#else
#define RT_PLACEMENT_OWNED rt_placement_owned
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_PLACEMENT_VARIANT==2
extern struct rt_placement_storage rt_placement_owned;
extern volatile struct rt_placement_hold rt_placement_hold;
#else
struct rt_placement_storage rt_placement_owned __attribute__((section(".data.placement")))={.marker=0x504c4143};
volatile struct rt_placement_hold rt_placement_hold __attribute__((section(".data.placement.hold")))={0};
#endif
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_placement_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define wait_loop rt_placement_native_loop
#else
static long (*wait_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long await_return(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_placement_hold.stop,0,0))return 1;
 return 0;
}
static unsigned long weight(unsigned long raw,unsigned shift){return shift?(raw>>shift)<2?2:raw>>shift:raw;}
static void snapshot(void)
{
 struct cfs_rq *rq=&RT_PLACEMENT_OWNED.rq;struct sched_entity *se=&RT_PLACEMENT_OWNED.target;
 struct rt_placement_view *v=&RT_PLACEMENT_OWNED.view;
 v->zero=rq->zero_vruntime;v->weight=rq->sum_weight;v->weighted=rq->sum_w_vruntime;v->shift=rq->sum_shift;
 v->current=!rq->curr?0:rq->curr==&RT_PLACEMENT_OWNED.current?1:99;
 v->current_vruntime=RT_PLACEMENT_OWNED.current.vruntime;v->current_weight=RT_PLACEMENT_OWNED.current.load.weight;v->on_rq=RT_PLACEMENT_OWNED.current.on_rq;
 v->placed_vruntime=se->vruntime;v->deadline=se->deadline;v->slice=se->slice;v->inv_weight=se->load.inv_weight;v->lag=se->vlag;
 v->relative=se->rel_deadline;v->custom=se->custom_slice;v->config=RT_PLACEMENT_SLICE;v->features=RT_PLACEMENT_FEATURES;
 v->queued=!rq->tasks_timeline.rb_root.rb_node?0:rq->tasks_timeline.rb_root.rb_node==&RT_PLACEMENT_OWNED.queued.run_node?1:99;
}
static void reset(unsigned pattern,u64 base)
{
 struct cfs_rq *rq=&RT_PLACEMENT_OWNED.rq;struct sched_entity *se=&RT_PLACEMENT_OWNED.target;
 struct sched_entity *current=&RT_PLACEMENT_OWNED.current,*queued=&RT_PLACEMENT_OWNED.queued;
 const unsigned features[8]={7,6,5,3,1,7,0,7};RT_PLACEMENT_FEATURES=(RT_PLACEMENT_FEATURES&~7U)|features[pattern];
 rq->zero_vruntime=base;rq->sum_shift=pattern==6?7:pattern==7?10:0;
 current->load.weight=1UL<<20;current->on_rq=pattern>=3 && pattern!=6;current->vruntime=base-29;current->slice=7000;
 queued->load.weight=1UL<<19;queued->vruntime=base+13;queued->run_node.__rb_parent_color=1;
 unsigned tree=pattern!=0 && pattern!=3;rq->tasks_timeline.rb_root.rb_node=tree?&queued->run_node:0;rq->tasks_timeline.rb_leftmost=tree?&queued->run_node:0;
 rq->sum_weight=tree?weight(queued->load.weight,rq->sum_shift):0;rq->sum_w_vruntime=rq->sum_weight*13;
 rq->curr=pattern>=2 && pattern!=6?current:0;rq->nr_queued=tree+(rq->curr && current->on_rq);
 se->load.weight=pattern==5?1UL<<18:pattern>=4?1UL<<22:1UL<<20;se->load.inv_weight=0;
 se->on_rq=0;se->vruntime=base+37;se->deadline=17;se->slice=10000;se->rel_deadline=pattern>=4;se->custom_slice=pattern&1;se->vlag=0;
 ++RT_PLACEMENT_OWNED.view.batches;
}
__attribute__((section("syscall"),used)) int rt_placement_entry(struct rt_placement_request *request)
{
 const unsigned pattern=request->pattern;const u64 probe=request->probe;const s64 feed=request->feed;
 if(pattern>7 || feed < -64 || feed>64)return -22;
 if(request->reset)reset(pattern,request->base);
 RT_PLACEMENT_SLICE+=feed;RT_PLACEMENT_OWNED.target.vlag=feed*1000;RT_PLACEMENT_OWNED.target.vruntime+=feed;
 request->before=RT_PLACEMENT_VARIANT;RT_PLACEMENT_OWNED.view.probe=probe;RT_PLACEMENT_OWNED.view.flags=(feed&1)?0x00080000:0;
 RT_PLACEMENT_OWNED.view.average=RT_PLACEMENT_AVERAGE(&RT_PLACEMENT_OWNED.rq);++RT_PLACEMENT_OWNED.view.calls;snapshot();
 if(request->hold){
  __sync_val_compare_and_swap(&rt_placement_hold.entered,0,1);wait_loop(8388608,await_return,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_placement_hold.stop,0,0)){rt_placement_hold.timed_out=1;return -110;}
 }
 RT_PLACEMENT_PLACE(&RT_PLACEMENT_OWNED.rq,&RT_PLACEMENT_OWNED.target,RT_PLACEMENT_OWNED.view.flags);++RT_PLACEMENT_OWNED.view.calls;snapshot();
 RT_PLACEMENT_OWNED.view.eligible=RT_PLACEMENT_ELIGIBLE(&RT_PLACEMENT_OWNED.rq,probe);++RT_PLACEMENT_OWNED.view.calls;snapshot();request->result=RT_PLACEMENT_OWNED.view;
 request->after=RT_PLACEMENT_VARIANT;return 0;
}
char rt_placement_license[] __attribute__((section("license"),used))="GPL";
