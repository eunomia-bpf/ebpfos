/* SPDX-License-Identifier: GPL-2.0-only */
/* Typed entry adapters and observations; Linux bodies are linked unchanged. */
#include "fs_types.h"
#define RT_DROP inode_just_drop
#define RT_DELETE pid_delete_dentry
#define RT_OPEN shmem_file_open
#ifndef RT_VERSION
#define RT_VERSION 1
#endif
extern int RT_DROP(struct inode *);
extern int RT_DELETE(const struct dentry *);
extern int RT_OPEN(struct inode *,struct file *);
struct observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work;};
#ifdef RT_LIFECYCLE
#define RT_WORKERS 16
#else
#define RT_WORKERS 8
#endif
struct setting {unsigned long long tids[RT_WORKERS];};
static struct observation drop __attribute__((section(".data.drop")))={0};
static struct observation del __attribute__((section(".data.del")))={0};
static struct observation open __attribute__((section(".data.open")))={0};
static const volatile struct setting setting __attribute__((section(".data.setting")))={0};
static unsigned long long (*task_id)(void)=(void *)14;
static long (*loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
static long delay(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<16;++i)__sync_fetch_and_add(&open.work,1);
 return 0;
}
__attribute__((section("fentry/inode_just_drop"),used)) long rt_drop(unsigned long long *ctx)
{
 __sync_fetch_and_add(&drop.entered,1);int r=RT_DROP((struct inode *)ctx[0]);
 if(!r)__sync_fetch_and_add(&drop.zero,1);else __sync_fetch_and_add(&drop.nonzero,1);
 if(r!=1)__sync_fetch_and_add(&drop.bad,1);
 __sync_fetch_and_add(&drop.completed,1);return r;
}
__attribute__((section("fentry/pid_delete_dentry"),used)) long rt_delete(unsigned long long *ctx)
{
 __sync_fetch_and_add(&del.entered,1);int r=RT_DELETE((const struct dentry *)ctx[0]);
 if(!r)__sync_fetch_and_add(&del.zero,1);else __sync_fetch_and_add(&del.nonzero,1);
 if(r!=0 && r!=1)__sync_fetch_and_add(&del.bad,1);
 __sync_fetch_and_add(&del.completed,1);return r;
}
__attribute__((section("fentry/shmem_file_open"),used)) long rt_open(unsigned long long *ctx)
{
 __sync_fetch_and_add(&open.entered,1);unsigned tid=(unsigned)task_id();int held=0;
 for(unsigned i=0;i<RT_WORKERS;++i)if(setting.tids[i]==tid){held=1;break;}
 if(held){open.first=RT_VERSION;__sync_fetch_and_add(&open.held_entered,1);loop(1048576,delay,(void *)0,0);}
 int r=RT_OPEN((struct inode *)ctx[0],(struct file *)ctx[1]);
 if(!(((struct file *)ctx[1])->f_mode & 4194304U))__sync_fetch_and_add(&open.bad,1);
 if(!r)__sync_fetch_and_add(&open.zero,1);else __sync_fetch_and_add(&open.nonzero,1);
 if(held){open.last=RT_VERSION;__sync_fetch_and_add(&open.held_completed,1);}
 __sync_fetch_and_add(&open.completed,1);return r;
}
char rt_license[] __attribute__((section("license"),used))="GPL";

/* Deliberately distinct from Linux; attachment ABI diagnostic only. */
__attribute__((section("fentry/__x64_sys_rseq"),used)) long rt_zero_control(unsigned long long *ctx)
{(void)ctx;return 0;}
