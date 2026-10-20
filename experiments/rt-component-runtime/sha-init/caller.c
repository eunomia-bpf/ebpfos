/* SPDX-License-Identifier: GPL-2.0-only */
#include "bound.h"
/* Compile the caller independently of the published implementation. Its
 * result and memory behavior must not be inferred from one resident version. */
extern unsigned rt_sha_apply(unsigned algorithm);
#ifdef RT_SHA_SWITCH
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_SHA_VARIANT==2
extern volatile struct rt_sha_hold rt_sha_hold;
#else
volatile struct rt_sha_hold rt_sha_hold __attribute__((section(".data.sha.hold")))={0};
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_sha_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define hold_loop rt_sha_native_loop
#else
static long (*hold_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long hold(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 return __sync_val_compare_and_swap(&rt_sha_hold.stop,0,0)?1:0;
}
static long benchmark(unsigned ordinal,void *unused)
{
 (void)unused;rt_sha_apply(ordinal&1);return 0;
}
#endif
__attribute__((section("syscall"),used))
int rt_sha_bound_entry(struct rt_sha_bound_request *request)
{
#ifdef RT_SHA_SWITCH
 if(request->repeat){
  if(request->repeat>4096)return -22;
  hold_loop(request->repeat,benchmark,(void *)0,0);return 0;
 }
#endif
 if(request->algorithm>1)return -22;
 request->before=rt_sha_apply(request->algorithm);
#ifdef RT_SHA_SWITCH
 if(request->hold){
  __sync_val_compare_and_swap(&rt_sha_hold.entered,0,1);
  hold_loop(8388608,hold,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_sha_hold.stop,0,0)){rt_sha_hold.timed_out=1;return -110;}
 }
#endif
 request->after=rt_sha_apply(request->algorithm^1);
 return 0;
}
