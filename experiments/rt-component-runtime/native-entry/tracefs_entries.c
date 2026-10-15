/* SPDX-License-Identifier: GPL-2.0-only */
#include "tracefs_types.h"
#include "tracefs_data.h"
struct tracefs_observation tracefs __attribute__((section(".data.tracefs")))={0};
const volatile unsigned long long tracefs_tids[8] __attribute__((section(".data.tracefs_setting")))={0};
const volatile unsigned long long tracefs_signal_masks[8] __attribute__((section(".data.tracefs_signals")))={0};
volatile struct tracefs_release tracefs_release_trace[8] __attribute__((section(".data.tracefs_trace")))={0};
struct tracefs_kinds {unsigned long long ordinary,event;};
static struct tracefs_kinds tracefs_kinds __attribute__((section(".data.tracefs_kinds")))={0};
static void record_kind(unsigned long long *ctx){struct dentry *d=(struct dentry *)ctx[2];if(d->d_fsdata)__sync_fetch_and_add(&tracefs_kinds.event,1);else __sync_fetch_and_add(&tracefs_kinds.ordinary,1);}
static long (*get_comm)(void *,unsigned)=(void *)16;
extern int tracefs_d_revalidate(struct inode *,const struct qstr *,struct dentry *,unsigned);
__attribute__((section("fentry/tracefs_d_revalidate"),used)) long long rt_tracefs(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(!__builtin_memcmp(comm,"busybox",8))__sync_fetch_and_add(&tracefs.busybox,1);
 record_kind(ctx);__sync_fetch_and_add(&tracefs.entered,1);int held=rt_tracefs_hold();
 long long value=tracefs_d_revalidate((struct inode *)ctx[0],(const struct qstr *)ctx[1],(struct dentry *)ctx[2],(unsigned)ctx[3]);
 if(held){tracefs.last=RT_VERSION;__sync_fetch_and_add(&tracefs.held_completed,1);}
 if(value)__sync_fetch_and_add(&tracefs.nonzero,1);else __sync_fetch_and_add(&tracefs.zero,1);
 __sync_fetch_and_add(&tracefs.completed,1);return value;
}
/* Native-only read-only observer; no replacement in the oracle guest. */
__attribute__((section("fexit/tracefs_d_revalidate"),used)) long rt_tracefs_observe(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(!__builtin_memcmp(comm,"busybox",8))__sync_fetch_and_add(&tracefs.busybox,1);
 record_kind(ctx);__sync_fetch_and_add(&tracefs.entered,1);if((int)ctx[4])__sync_fetch_and_add(&tracefs.nonzero,1);else __sync_fetch_and_add(&tracefs.zero,1);__sync_fetch_and_add(&tracefs.completed,1);return 0;
}
char tracefs_license[] __attribute__((section("license"),used))="GPL";
