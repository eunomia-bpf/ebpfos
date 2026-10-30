// SPDX-License-Identifier: GPL-2.0-only
/* Exercise the kernel's actual bitmap and range functions against byte ranges. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include <errno.h>
typedef uint64_t u64;
typedef uint32_t u32;
typedef int64_t s64;
typedef int32_t s32;
#define U64_MAX UINT64_MAX
#define S64_MIN INT64_MIN
#define BIT_ULL(i) (UINT64_C(1) << (i))
#define DIV_ROUND_UP(x,y) (((x)+(y)-1)/(y))
#define max_t(t,a,b) ((t)(a) > (t)(b) ? (t)(a) : (t)(b))
#define IS_ERR(p) ((uintptr_t)(p) >= (uintptr_t)-4095)
#define PTR_ERR(p) ((long)(p))
#include "mask_types.h"
struct func_instance { struct per_frame_masks masks; bool fail; };
static struct per_frame_masks *alloc_frame_masks(struct func_instance *instance,
                                                u32 frame,u32 instruction)
{
 (void)frame;(void)instruction;
 return instance->fail ? (void *)(intptr_t)-ENOMEM : &instance->masks;
}
#include "mask_functions.h"

static void ranges(struct func_instance *instance)
{
 const int offsets[]={0,1,-1,-3,-4,-7,-8,-10,-255,-256,-257,-7680,-MAX_BPF_STACK,-2*MAX_BPF_STACK};
 const s64 widths[]={0,1,3,4,8,17,-1,-3,-4,-8,-17,S64_MIN};
 for(unsigned i=0;i<sizeof(offsets)/sizeof(*offsets);i++)
  for(unsigned j=0;j<sizeof(widths)/sizeof(*widths);j++) {
   int off=offsets[i];s64 width=widths[j];
   memset(&instance->masks,0,sizeof(instance->masks));
   spis_or_range(&instance->masks.may_read,2,2);
   spis_or_range(&instance->masks.must_write,5,5);
   assert(!record_stack_access_off(instance,off,width,0,0));
   for(unsigned slot=0;slot<STACK_SLOTS;slot++) {
    s64 first=-(s64)(slot+1)*4,last=first+4;
    bool read=slot==2,write=slot==5;
    if(off<0 && width) {
     if(width==S64_MIN)read|=first<0 && off<last;
     else if(width>0)read|=first<off+width && off<last;
     else write|=off<=first && last<=off-width;
    }
    assert(spis_test_bit(&instance->masks.may_read,slot)==read);
    assert(spis_test_bit(&instance->masks.must_write,slot)==write);
   }
  }
 instance->fail=true;
 assert(record_stack_access_off(instance,-8,8,0,0)==-ENOMEM);
 assert(!record_stack_access_off(instance,0,8,0,0));
 instance->fail=false;
}
int main(void)
{
 struct func_instance *instance=calloc(1,sizeof(*instance));
 spis_t *a=calloc(1,sizeof(*a)),*b=calloc(1,sizeof(*b));
 assert(instance && a && b);
 assert(spis_is_zero(a));
 spis_or_range(a,61,70);spis_or_range(b,64,STACK_SLOTS+100);
 spis_or(a,b);
 for(unsigned i=0;i<STACK_SLOTS;i++)assert(spis_test_bit(a,i)==(i>=61));
 spis_and(a,b);assert(spis_equal(a,b));
 spis_or(a,a);assert(spis_equal(a,b));
 spis_not(a);
 for(unsigned i=0;i<STACK_SLOTS;i++)assert(spis_test_bit(a,i)==(i<64));
 assert(!mark_stack_read(instance,0,0,&all_stack_slots));
 for(unsigned i=0;i<STACK_SLOTS;i++)assert(spis_test_bit(&instance->masks.may_read,i));
 instance->fail=true;assert(mark_stack_read(instance,0,0,a)==-ENOMEM);instance->fail=false;
 ranges(instance);free(a);free(b);free(instance);return 0;
}
