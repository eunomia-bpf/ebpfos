/* SPDX-License-Identifier: GPL-2.0-only */
#include "timestamp_types.h"
#include "timestamp_data.h"
struct timestamp_observation timestamp __attribute__((section(".data.timestamp")))={0};
const volatile unsigned long long timestamp_tids[8] __attribute__((section(".data.timestamp_setting")))={0};
const volatile unsigned long long timestamp_signal_masks[8] __attribute__((section(".data.timestamp_signals")))={0};
volatile struct timestamp_release timestamp_release_trace[8] __attribute__((section(".data.timestamp_trace")))={0};
struct timestamp_kinds {unsigned long long negative,normal,carry,checked;};
static struct timestamp_kinds timestamp_kinds __attribute__((section(".data.timestamp_kinds")))={0};
static long (*get_comm)(void *,unsigned)=(void *)16;
extern void set_normalized_timespec64(struct timespec64 *,long long,long long);
/* Diagnostic arithmetic checks the actual output fields. Unsigned arithmetic
 * preserves the kernel's wrapping seconds, including the signed endpoints. */
static void record_result(struct timespec64 *ts,unsigned long long sec,long long nsec)
{
 unsigned long long magnitude=nsec<0?0ULL-(unsigned long long)nsec:(unsigned long long)nsec;
 unsigned long long q=magnitude/1000000000ULL,r=magnitude%1000000000ULL;
 if(nsec<0){q=0ULL-q;if(r){--q;r=1000000000ULL-r;}__sync_fetch_and_add(&timestamp_kinds.negative,1);}
 else if(nsec>=1000000000LL)__sync_fetch_and_add(&timestamp_kinds.carry,1);
 else __sync_fetch_and_add(&timestamp_kinds.normal,1);
 if((unsigned long long)ts->tv_sec!=sec+q||(unsigned long long)ts->tv_nsec!=r)__sync_fetch_and_add(&timestamp.bad,1);
 __sync_fetch_and_add(&timestamp_kinds.checked,1);
}
__attribute__((section("fentry/set_normalized_timespec64"),used)) long rt_timestamp(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(!__builtin_memcmp(comm,"busybox",8))__sync_fetch_and_add(&timestamp.busybox,1);
 __sync_fetch_and_add(&timestamp.entered,1);int held=rt_timestamp_hold();
 struct timespec64 *ts=(struct timespec64 *)ctx[0];
 set_normalized_timespec64(ts,(long long)ctx[1],(long long)ctx[2]);
 record_result(ts,ctx[1],(long long)ctx[2]);
 if(held){timestamp.last=RT_VERSION;__sync_fetch_and_add(&timestamp.held_completed,1);}
 __sync_fetch_and_add(&timestamp.zero,1);__sync_fetch_and_add(&timestamp.completed,1);return 0;
}
/* The separate native guest observes the original two output fields. */
__attribute__((section("fexit/set_normalized_timespec64"),used)) long rt_timestamp_observe(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(!__builtin_memcmp(comm,"busybox",8))__sync_fetch_and_add(&timestamp.busybox,1);
 __sync_fetch_and_add(&timestamp.entered,1);record_result((struct timespec64 *)ctx[0],ctx[1],(long long)ctx[2]);
 __sync_fetch_and_add(&timestamp.zero,1);__sync_fetch_and_add(&timestamp.completed,1);return 0;
}
char timestamp_license[] __attribute__((section("license"),used))="GPL";
