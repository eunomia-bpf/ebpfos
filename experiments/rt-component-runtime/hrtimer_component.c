/* SPDX-License-Identifier: GPL-2.0-only */
#include "hrtimer_component.h"
extern ktime_t RT_HRTIMER_UPDATE(struct hrtimer_cpu_base *);
extern ktime_t RT_HRTIMER_QUERY(struct hrtimer_cpu_base *,unsigned);
_Static_assert(sizeof(struct hrtimer_cpu_base)==SOURCE_SIZE_hrtimer_cpu_base,"source cpu extent");
_Static_assert(sizeof(struct hrtimer)==SOURCE_SIZE_hrtimer,"source timer extent");
#ifdef RT_HRTIMER_LAYOUT
#include "hrtimer_layout_types.h"
#if RT_HRTIMER_VARIANT==1
#define RT_HRTIMER_OWNED rt_hrtimer_layout_old.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_hrtimer_record rt_hrtimer_layout_old __attribute__((section(".data.hrtimer.old")))={.state={.marker=0x4852544d}};
#endif
#else
#define RT_HRTIMER_OWNED rt_hrtimer_layout_new.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_hrtimer_record_v2 rt_hrtimer_layout_new __attribute__((section(".data.hrtimer.new")))={.state={.marker=0x4852544d}};
#endif
#endif
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
volatile struct rt_hrtimer_hold rt_hrtimer_hold __attribute__((section(".data.hrtimer.hold")))={0};
#endif
#else
#define RT_HRTIMER_OWNED rt_hrtimer_owned
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_HRTIMER_VARIANT==2
extern struct rt_hrtimer_storage rt_hrtimer_owned;
extern volatile struct rt_hrtimer_hold rt_hrtimer_hold;
#else
struct rt_hrtimer_storage rt_hrtimer_owned __attribute__((section(".data.hrtimer")))={.marker=0x4852544d};
volatile struct rt_hrtimer_hold rt_hrtimer_hold __attribute__((section(".data.hrtimer.hold")))={0};
#endif
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_hrtimer_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define wait_loop rt_hrtimer_native_loop
#else
static long (*wait_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long await_return(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_hrtimer_hold.stop,0,0))return 1;
 return 0;
}
static unsigned timer_index(struct hrtimer *p)
{
 if(!p)return 0;
#pragma clang loop unroll(full)
 for(unsigned i=0;i<8;++i)if(p==&RT_HRTIMER_OWNED.timers[i])return i+1;
 return 99;
}
static void snapshot(unsigned mask)
{
 struct hrtimer_cpu_base *cpu=&RT_HRTIMER_OWNED.cpu;struct rt_hrtimer_view *v=&RT_HRTIMER_OWNED.view;
 v->expires=cpu->expires_next;v->soft_expires=cpu->softirq_expires_next;v->active=cpu->active_bases;v->softirq=cpu->softirq_activated;
 v->next=timer_index(cpu->next_timer);v->soft_next=timer_index(cpu->softirq_next_timer);v->mask=mask;v->null_functions=0;
#pragma clang loop unroll(full)
 for(unsigned i=0;i<8;++i){
  struct hrtimer_clock_base *b=&cpu->clock_base[i];struct hrtimer *t=&RT_HRTIMER_OWNED.timers[i];
  v->first[i]=!b->active.rb_root.rb_leftmost?0:b->active.rb_root.rb_leftmost==&t->node.node?i+1:99;
  v->timer_base[i]=!t->base?0:t->base==b?i+1:99;v->queued[i]=t->is_queued;
  v->clock_expires[i]=b->expires_next;v->offsets[i]=b->offset;v->timer_expires[i]=t->node.expires;
  if(!t->function)++v->null_functions;
 }
}
static void reset(unsigned pattern,ktime_t base)
{
 struct hrtimer_cpu_base *cpu=&RT_HRTIMER_OWNED.cpu;
 const unsigned masks[8]={0,5,160,255,255,34,255,255};cpu->active_bases=masks[pattern];cpu->softirq_activated=pattern==4;
 cpu->expires_next=0x111111;cpu->softirq_expires_next=0x222222;cpu->next_timer=&RT_HRTIMER_OWNED.timers[7];cpu->softirq_next_timer=&RT_HRTIMER_OWNED.timers[7];
#pragma clang loop unroll(full)
 for(unsigned i=0;i<8;++i){
  struct hrtimer_clock_base *b=&cpu->clock_base[i];struct hrtimer *t=&RT_HRTIMER_OWNED.timers[i];unsigned active=(cpu->active_bases>>i)&1;
  b->cpu_base=cpu;b->offset=pattern==5?0:pattern==6?4096:pattern==7?(ktime_t)i*401:((ktime_t)(i%3)-1)*37;
  b->expires_next=active?base+(pattern==5?1000:1000+(ktime_t)i*97):0x7fffffffffffffffLL;
  b->active.rb_root.rb_root.rb_node=active?&t->node.node.node:0;b->active.rb_root.rb_leftmost=active?&t->node.node:0;
  t->node.node.node.__rb_parent_color=1;t->node.expires=b->expires_next;t->base=b;t->is_queued=active;t->is_soft=i>=4;t->is_hard=i<4;
 }
 ++RT_HRTIMER_OWNED.view.batches;
}
__attribute__((section("syscall"),used)) int rt_hrtimer_entry(struct rt_hrtimer_request *request)
{
 const unsigned pattern=request->pattern,mask=request->mask,index=request->index;const ktime_t delta=request->delta,base=request->base;
 if(pattern>7 || index>7 || delta < -64 || delta>64 || base < -1000000 || base>1000000 || (mask!=15 && mask!=240 && mask!=255))return -22;
 if(request->reset)reset(pattern,base);
 if((RT_HRTIMER_OWNED.cpu.active_bases>>index)&1){RT_HRTIMER_OWNED.cpu.clock_base[index].expires_next+=delta;RT_HRTIMER_OWNED.timers[index].node.expires+=delta;}
 request->before=RT_HRTIMER_VARIANT;
 RT_HRTIMER_OWNED.view.update_result=RT_HRTIMER_UPDATE(&RT_HRTIMER_OWNED.cpu);++RT_HRTIMER_OWNED.view.calls;snapshot(mask);
 if(request->hold){
  __sync_val_compare_and_swap(&rt_hrtimer_hold.entered,0,1);wait_loop(8388608,await_return,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_hrtimer_hold.stop,0,0)){rt_hrtimer_hold.timed_out=1;return -110;}
 }
 RT_HRTIMER_OWNED.view.query_result=RT_HRTIMER_QUERY(&RT_HRTIMER_OWNED.cpu,mask);++RT_HRTIMER_OWNED.view.calls;snapshot(mask);
 request->result=RT_HRTIMER_OWNED.view;request->after=RT_HRTIMER_VARIANT;return 0;
}
char rt_hrtimer_license[] __attribute__((section("license"),used))="GPL";
