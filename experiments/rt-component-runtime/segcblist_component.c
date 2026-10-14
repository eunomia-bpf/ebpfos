/* SPDX-License-Identifier: GPL-2.0-only */
#include <stdbool.h>
#include "segcblist_component.h"
extern void RT_SEGCBLIST_ADVANCE(struct rcu_segcblist *,unsigned long);
extern bool RT_SEGCBLIST_ACCELERATE(struct rcu_segcblist *,unsigned long);
#ifdef RT_SEGCBLIST_LAYOUT
#include "segcblist_layout_types.h"
#if RT_SEGCBLIST_VARIANT==2
#define RT_SEGCBLIST_OWNED rt_segcblist_layout_new.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_segcblist_record_v2 rt_segcblist_layout_new __attribute__((section(".data.seg.new")))={.state={.magic=0x53474342}};
#endif
#else
#define RT_SEGCBLIST_OWNED rt_segcblist_layout_old.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_segcblist_record rt_segcblist_layout_old __attribute__((section(".data.seg.old")))={.state={.magic=0x53474342}};
#endif
#endif
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
volatile struct rt_segcblist_hold rt_segcblist_hold __attribute__((section(".data.segcblist.hold")))={0};
#endif
#else
#define RT_SEGCBLIST_OWNED rt_segcblist_owned
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_SEGCBLIST_VARIANT==2
extern struct rt_segcblist_storage rt_segcblist_owned;
extern volatile struct rt_segcblist_hold rt_segcblist_hold;
#else
struct rt_segcblist_storage rt_segcblist_owned __attribute__((section(".data.segcblist")))={.magic=0x53474342};
volatile struct rt_segcblist_hold rt_segcblist_hold __attribute__((section(".data.segcblist.hold")))={0};
#endif
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_segcblist_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define wait_loop rt_segcblist_native_loop
#else
static long (*wait_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long await_return(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_segcblist_hold.stop,0,0))return 1;
 return 0;
}
static unsigned node_index(struct callback_head *node)
{
 if(!node)return 0;
#pragma clang loop unroll(full)
 for(unsigned i=0;i<8;++i)if(node==&RT_SEGCBLIST_OWNED.nodes[i])return i+1;
 return 99;
}
static unsigned tail_index(struct callback_head **tail)
{
 if(tail==&RT_SEGCBLIST_OWNED.list.head)return 0;
#pragma clang loop unroll(full)
 for(unsigned i=0;i<8;++i)if(tail==&RT_SEGCBLIST_OWNED.nodes[i].next)return i+1;
 return 99;
}
static void snapshot(void)
{
 struct rcu_segcblist *list=&RT_SEGCBLIST_OWNED.list;
 struct rt_segcblist_view *view=&RT_SEGCBLIST_OWNED.view;
#pragma clang loop unroll(full)
 for(unsigned i=0;i<4;++i){view->seq[i]=list->gp_seq[i];view->lengths[i]=list->seglen[i];view->tails[i]=tail_index(list->tails[i]);}
#pragma clang loop unroll(full)
 for(unsigned i=0;i<8;++i)view->next[i]=node_index(RT_SEGCBLIST_OWNED.nodes[i].next);
 view->head=node_index(list->head);view->flags=list->flags;view->null_functions=0;
#pragma clang loop unroll(full)
 for(unsigned i=0;i<8;++i)if(!RT_SEGCBLIST_OWNED.nodes[i].func)view->null_functions++;
 view->total=list->len;view->ready=1;
}
static void reset_list(unsigned pattern,unsigned long base)
{
 struct rcu_segcblist *list=&RT_SEGCBLIST_OWNED.list;
 unsigned lengths[4];
 switch(pattern){case 0:lengths[0]=0;lengths[1]=2;lengths[2]=2;lengths[3]=4;break;
 case 1:lengths[0]=1;lengths[1]=0;lengths[2]=0;lengths[3]=7;break;
 case 2:lengths[0]=2;lengths[1]=3;lengths[2]=0;lengths[3]=3;break;
 default:lengths[0]=0;lengths[1]=0;lengths[2]=0;lengths[3]=0;break;}
#pragma clang loop unroll(full)
 for(unsigned i=0;i<8;++i){RT_SEGCBLIST_OWNED.nodes[i].next=i==7?0:&RT_SEGCBLIST_OWNED.nodes[i+1];RT_SEGCBLIST_OWNED.nodes[i].func=0;}
 list->head=pattern==3?0:&RT_SEGCBLIST_OWNED.nodes[0];unsigned end=0;
#pragma clang loop unroll(full)
 for(unsigned i=0;i<4;++i){end+=lengths[i];list->seglen[i]=lengths[i];list->gp_seq[i]=base+i*2;
  /* Explicit finite pointer selection keeps every published tail typed. */
  switch(end){case 0:list->tails[i]=&list->head;break;
  case 1:list->tails[i]=&RT_SEGCBLIST_OWNED.nodes[0].next;break;
  case 2:list->tails[i]=&RT_SEGCBLIST_OWNED.nodes[1].next;break;
  case 3:list->tails[i]=&RT_SEGCBLIST_OWNED.nodes[2].next;break;
  case 4:list->tails[i]=&RT_SEGCBLIST_OWNED.nodes[3].next;break;
  case 5:list->tails[i]=&RT_SEGCBLIST_OWNED.nodes[4].next;break;
  case 6:list->tails[i]=&RT_SEGCBLIST_OWNED.nodes[5].next;break;
  case 7:list->tails[i]=&RT_SEGCBLIST_OWNED.nodes[6].next;break;
  default:list->tails[i]=&RT_SEGCBLIST_OWNED.nodes[7].next;break;}}
 list->len=pattern==3?0:8;list->flags=1;RT_SEGCBLIST_OWNED.view.batches++;
}
__attribute__((section("syscall"),used)) int rt_segcblist_entry(struct rt_segcblist_request *request)
{
 const unsigned long advance=request->advance,accelerate=request->accelerate;
 const unsigned reset=request->reset,pattern=request->pattern;
 if(pattern>3)return -22;
 if(reset)reset_list(pattern,request->base);
 request->before=RT_SEGCBLIST_VARIANT;
 RT_SEGCBLIST_ADVANCE(&RT_SEGCBLIST_OWNED.list,advance);RT_SEGCBLIST_OWNED.view.calls++;snapshot();
 if(request->hold){
  __sync_val_compare_and_swap(&rt_segcblist_hold.entered,0,1);
  wait_loop(8388608,await_return,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_segcblist_hold.stop,0,0)){rt_segcblist_hold.timed_out=1;return -110;}
 }
 RT_SEGCBLIST_OWNED.view.accelerated=RT_SEGCBLIST_ACCELERATE(&RT_SEGCBLIST_OWNED.list,accelerate);
 RT_SEGCBLIST_OWNED.view.calls++;snapshot();request->result=RT_SEGCBLIST_OWNED.view;
 request->after=RT_SEGCBLIST_VARIANT;return 0;
}
char rt_segcblist_license[] __attribute__((section("license"),used))="GPL";
