/* SPDX-License-Identifier: GPL-2.0-only */
#include "layout_types.h"
#include "layout_fixture.h"
#if RT_LAYOUT_VERSION==1
#define SOURCE_TYPE minmax
#define STORAGE rt_layout_old
#else
#define SOURCE_TYPE minmax_v2
#define STORAGE rt_layout_new
#endif
extern unsigned int RT_LAYOUT_SOURCE(struct SOURCE_TYPE *,unsigned int,unsigned int,unsigned int);
__attribute__((noinline)) int RT_LAYOUT_SEGMENT(const struct rt_layout_request *request)
{
 unsigned int slot=request->slot;
 if(slot>=3) return -22;
 unsigned int seed=request->seed;
 rt_layout_control_data.first[slot]=RT_LAYOUT_VERSION;
 rt_layout_control_data.returned[slot]=RT_LAYOUT_SOURCE(&STORAGE.objects[slot],16,0xfffffff1U+seed,99+seed);
 ++rt_layout_control_data.calls[slot];
 __sync_fetch_and_or(&rt_layout_control_data.waiting,1U<<slot);
 if(!request->operation) {int error=rt_layout_hold(slot);if(error)return error;}
 rt_layout_control_data.returned[slot]=RT_LAYOUT_SOURCE(&STORAGE.objects[slot],16,17+seed,94+seed);
 ++rt_layout_control_data.calls[slot];
 rt_layout_control_data.second[slot]=RT_LAYOUT_VERSION;
#if RT_LAYOUT_VERSION==2
 /* Test-owned extra-field mutation, only inside its actual new-layout user. */
 if(request->operation==12) STORAGE.objects[slot].reserved=seed;
#endif
 return 0;
}
