/* SPDX-License-Identifier: GPL-2.0-only */
/* Original portable C body; native adapters supply allocation and list life. */
#include "owned_epoch_types.h"
extern unsigned int v_heap_live;
extern void *v_heap_values[32];
extern void *v_heap_alloc(unsigned long) __attribute__((__malloc__,alloc_size(1)));
extern unsigned long v_heap_insert(void *);
extern unsigned long v_heap_remove(unsigned long);
extern void v_heap_pause(void);
#define JOIN_(a,b) a##b
#define JOIN(a,b) JOIN_(a,b)
#ifndef HEAP_SUFFIX
#define HEAP_SUFFIX
#endif
#ifdef HEAP_WIDE
#define RECORD struct v_epoch_new
#else
#define RECORD struct v_epoch_old
#endif
#define HEAP_ENTRY __attribute__((__noinline__,__no_instrument_function__,__patchable_function_entry__(5,0)))
HEAP_ENTRY unsigned long JOIN(v_dyn_sum,HEAP_SUFFIX)(unsigned long unused)
{
 unsigned long result=0;(void)unused;
#ifdef HEAP_HOLD
 v_heap_pause();
#endif
 for(unsigned int i=0;i<v_heap_live;++i){RECORD *p=v_heap_values[i];result+=p->a+p->b;}
 return result;
}
HEAP_ENTRY unsigned long JOIN(v_dyn_add,HEAP_SUFFIX)(unsigned long value)
{
 unsigned long result=0;
 for(unsigned int i=0;i<v_heap_live;++i){RECORD *p=v_heap_values[i];p->a+=value;result+=p->a+p->b;}
 return result;
}
HEAP_ENTRY unsigned long JOIN(v_dyn_create,HEAP_SUFFIX)(unsigned long seed)
{
 if(v_heap_live==32)return 0;
 RECORD *p=v_heap_alloc(sizeof(*p));if(!p)return 0;
 p->a=seed;p->b=7;return v_heap_insert(p);
}
HEAP_ENTRY unsigned long JOIN(v_dyn_remove,HEAP_SUFFIX)(unsigned long id)
{
#ifdef HEAP_HOLD
 v_heap_pause();
#endif
 return v_heap_remove(id);
}
