/* SPDX-License-Identifier: GPL-2.0-only */
#include "pcpu_types.h"
#include "layout_fixture.h"
#if RT_LAYOUT_VERSION==1
#define SOURCE_TYPE pcpu_block_md
#define STORAGE rt_layout_old
#else
#define SOURCE_TYPE pcpu_block_md_v2
#define STORAGE rt_layout_new
#endif
extern void RT_LAYOUT_SOURCE(struct SOURCE_TYPE *,int,int);
__attribute__((noinline)) int RT_LAYOUT_SEGMENT(const struct rt_layout_request *request)
{
 unsigned int slot=request->slot;
 if(slot>=3)return -22;
 unsigned int seed=request->seed%8,start=seed*16;
 rt_layout_control_data.first[slot]=RT_LAYOUT_VERSION;
 RT_LAYOUT_SOURCE(&STORAGE.objects[slot],start,start+8+seed);
 ++rt_layout_control_data.calls[slot];
 __sync_fetch_and_or(&rt_layout_control_data.waiting,1U<<slot);
 if(!request->operation){int error=rt_layout_hold(slot);if(error)return error;}
 RT_LAYOUT_SOURCE(&STORAGE.objects[slot],124-seed,128);
 ++rt_layout_control_data.calls[slot];
 rt_layout_control_data.returned[slot]=STORAGE.objects[slot].contig_hint;
 rt_layout_control_data.second[slot]=RT_LAYOUT_VERSION;
#if RT_LAYOUT_VERSION==2
 if(request->operation==12)STORAGE.objects[slot].reserved=request->seed;
#endif
 return 0;
}
