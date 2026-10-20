/* SPDX-License-Identifier: GPL-2.0-only */
#include "batch.h"
extern unsigned rt_sha_apply(unsigned);
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern unsigned long long wk_native_clock(void);
#define clock_now wk_native_clock
#else
static unsigned long long (*clock_now)(void)=(void *)5;
#endif
/* This bounded request fixture is compiled independently of its component.
 * The clock brackets a batch of actual source calls; no tracing is installed. */
__attribute__((section("syscall"),used))
int wk_sha_batch_entry(struct wk_sha_batch *request)
{
 if(request->algorithm>1 || request->count>256)return -22;
 unsigned count=request->count, result=0, algorithm=request->algorithm;
 unsigned long long begin=clock_now();
 for(unsigned i=0;i<count;++i)result+=rt_sha_apply(algorithm);
 request->elapsed=clock_now()-begin;
 request->result=result;
 return 0;
}
