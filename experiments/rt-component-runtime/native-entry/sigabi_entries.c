/* SPDX-License-Identifier: GPL-2.0-only */
#include "sigabi_types.h"
#include "sigabi_data.h"
struct sigabi_observation sigabi __attribute__((section(".data.sigabi")))={0};
const volatile unsigned long long sigabi_tids[8] __attribute__((section(".data.sigabi_setting")))={0};
const volatile unsigned long long sigabi_signal_masks[8] __attribute__((section(".data.sigabi_signals")))={0};
volatile struct sigabi_release sigabi_release_trace[8] __attribute__((section(".data.sigabi_trace")))={0};
static long (*get_comm)(void *,unsigned)=(void *)16;
extern void sigaction_compat_abi(struct k_sigaction *,struct k_sigaction *);
__attribute__((section("fentry/sigaction_compat_abi"),used)) long long rt_sigabi(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(!__builtin_memcmp(comm,"busybox",8))__sync_fetch_and_add(&sigabi.busybox,1);
 __sync_fetch_and_add(&sigabi.entered,1);int held=rt_sigabi_hold();
 sigaction_compat_abi((struct k_sigaction *)ctx[0],(struct k_sigaction *)ctx[1]);long long value=0;
 if(held){sigabi.last=RT_VERSION;__sync_fetch_and_add(&sigabi.held_completed,1);}
 if(value)__sync_fetch_and_add(&sigabi.nonzero,1);else __sync_fetch_and_add(&sigabi.zero,1);
 __sync_fetch_and_add(&sigabi.completed,1);return value;
}
/* Native-only read-only observer; no replacement in the oracle guest. */
__attribute__((section("fexit/sigaction_compat_abi"),used)) long rt_sigabi_observe(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(!__builtin_memcmp(comm,"busybox",8))__sync_fetch_and_add(&sigabi.busybox,1);
 __sync_fetch_and_add(&sigabi.entered,1);(void)ctx;__sync_fetch_and_add(&sigabi.zero,1);__sync_fetch_and_add(&sigabi.completed,1);return 0;
}
char sigabi_license[] __attribute__((section("license"),used))="GPL";
