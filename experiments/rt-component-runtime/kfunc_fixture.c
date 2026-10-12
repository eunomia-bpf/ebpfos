/* SPDX-License-Identifier: GPL-2.0-only */
#include "minmax_fixture.h"
extern u32 minmax_running_min(struct minmax *, u32, u32, u32);
extern u32 minmax_running_max(struct minmax *, u32, u32, u32);
struct rt_observation rt_observation;
struct bpf_iter_num { unsigned long long __opaque[1]; } __attribute__((aligned(8)));
#ifdef RT_KFUNC_NATIVE
static u32 iter_value(u32 value) { return value; }
#else
#ifdef RT_KFUNC_MISSING
#define bpf_iter_num_new bpf_missing_iter_num_new
#endif
#ifdef RT_KFUNC_SCALAR
extern int bpf_iter_num_new(unsigned long pointer,int start,int end)
#else
extern int bpf_iter_num_new(struct bpf_iter_num *pointer,int start,int end)
#endif
#ifndef RT_KFUNC_ORDINARY
 __attribute__((section(".ksyms")))
#endif
;
extern int *bpf_iter_num_next(struct bpf_iter_num *) __attribute__((section(".ksyms")));
extern void bpf_iter_num_destroy(struct bpf_iter_num *) __attribute__((section(".ksyms")));
static u32 iter_value(u32 value)
{
#ifdef RT_KFUNC_SCALAR
 return bpf_iter_num_new(42,value,value+1);
#else
#ifdef RT_KFUNC_SHORT
 u32 short_state;
 struct bpf_iter_num *iterator=(struct bpf_iter_num *)&short_state;
#else
 struct bpf_iter_num state;
 struct bpf_iter_num *iterator=&state;
#endif
 bpf_iter_num_new(iterator,value,value+1);
 int *next=bpf_iter_num_next(iterator);
 u32 result=next?*next:0;
 bpf_iter_num_destroy(iterator);
 return result;
#endif
}
#endif
__attribute__((section("syscall"),used))
int rt_kfunc_entry(const struct rt_request *request)
{
 if (request->reset) {
  struct minmax_sample sample={request->time,request->measurement};
  rt_observation.state.s[0]=sample;
  rt_observation.state.s[1]=sample;
  rt_observation.state.s[2]=sample;
 }
 u32 value = request->operation ?
  minmax_running_max(&rt_observation.state,request->window,request->time,request->measurement) :
  minmax_running_min(&rt_observation.state,request->window,request->time,request->measurement);
 rt_observation.returned=value;
 ++rt_observation.calls;
 return iter_value(value);
}
char rt_kfunc_license[] __attribute__((section("license"),used))="GPL";
