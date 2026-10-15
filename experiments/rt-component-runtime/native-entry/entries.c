/* SPDX-License-Identifier: GPL-2.0-only */
/* Typed entry adapters and observations; Linux bodies are linked unchanged. */
#include "fs_types.h"
#ifdef RT_BUSYBOX_LOAD
#include "pelt_samples.h"
#endif
#ifndef RT_VERSION
#define RT_VERSION 1
#endif
#ifndef RT_BUSYBOX_SETUP
extern int inode_just_drop(struct inode *);
extern int pid_delete_dentry(const struct dentry *);
extern int shmem_file_open(struct inode *,struct file *);
#define RT_DROP inode_just_drop
#define RT_DELETE pid_delete_dentry
#define RT_OPEN shmem_file_open
#endif
struct observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work;
#if defined(RT_BUSYBOX_SETUP) || defined(RT_SECONDARY_OBSERVE)
 unsigned long long busybox;
#endif
};
#ifdef RT_LIFECYCLE
#define RT_WORKERS 16
#else
#define RT_WORKERS 8
#endif
struct setting {unsigned long long tids[RT_WORKERS];};
#ifndef RT_BUSYBOX_SETUP
static struct observation drop __attribute__((section(".data.drop")))={0};
static struct observation del __attribute__((section(".data.del")))={0};
static struct observation open __attribute__((section(".data.open")))={0};
#else
static struct observation ops __attribute__((section(".data.ops")))={0};
static struct observation flags __attribute__((section(".data.flags")))={0};
static unsigned long long spin_work __attribute__((section(".data.hold")))=0;
#ifdef RT_BUSYBOX_EXEC
static struct observation exec __attribute__((section(".data.exec")))={0};
#endif
#ifdef RT_BUSYBOX_SCHED
static struct observation avg __attribute__((section(".data.avg")))={0};
static struct observation eligible __attribute__((section(".data.eligible")))={0};
#endif
#ifdef RT_BUSYBOX_LOAD
static struct observation pelt __attribute__((section(".data.pelt")))={0};
#endif
#endif
static const volatile struct setting setting __attribute__((section(".data.setting")))={0};
#if defined(RT_BUSYBOX_SETUP) || defined(RT_SECONDARY_OBSERVE)
static long (*get_comm)(void *,unsigned)=(void *)16;
#define RECORD_BUSYBOX(o) do {char comm[16]={0};get_comm(comm,16);if(__builtin_memcmp(comm,"busybox",8)==0)__sync_fetch_and_add(&(o).busybox,1);}while(0)
#endif
static unsigned long long (*task_id)(void)=(void *)14;
static long (*loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
static long delay(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
#ifdef RT_BUSYBOX_SETUP
 for(unsigned i=0;i<16;++i)__sync_fetch_and_add(&spin_work,1);
#else
 for(unsigned i=0;i<16;++i)__sync_fetch_and_add(&open.work,1);
#endif
 return 0;
}
#ifndef RT_BUSYBOX_SETUP
__attribute__((section("fentry/inode_just_drop"),used)) long rt_drop(unsigned long long *ctx)
{
#ifdef RT_SECONDARY_OBSERVE
 RECORD_BUSYBOX(drop);
#endif
 __sync_fetch_and_add(&drop.entered,1);int r=RT_DROP((struct inode *)ctx[0]);
 if(!r)__sync_fetch_and_add(&drop.zero,1);else __sync_fetch_and_add(&drop.nonzero,1);
 if(r!=1)__sync_fetch_and_add(&drop.bad,1);
 __sync_fetch_and_add(&drop.completed,1);return r;
}
__attribute__((section("fentry/pid_delete_dentry"),used)) long rt_delete(unsigned long long *ctx)
{
#ifdef RT_SECONDARY_OBSERVE
 RECORD_BUSYBOX(del);
#endif
 __sync_fetch_and_add(&del.entered,1);int r=RT_DELETE((const struct dentry *)ctx[0]);
 if(!r)__sync_fetch_and_add(&del.zero,1);else __sync_fetch_and_add(&del.nonzero,1);
 if(r!=0 && r!=1)__sync_fetch_and_add(&del.bad,1);
 __sync_fetch_and_add(&del.completed,1);return r;
}
__attribute__((section("fentry/shmem_file_open"),used)) long rt_open(unsigned long long *ctx)
{
#ifdef RT_SECONDARY_OBSERVE
 RECORD_BUSYBOX(open);
#endif
 __sync_fetch_and_add(&open.entered,1);unsigned tid=(unsigned)task_id();int held=0;
 for(unsigned i=0;i<RT_WORKERS;++i)if(setting.tids[i]==tid){held=1;break;}
 if(held){open.first=RT_VERSION;__sync_fetch_and_add(&open.held_entered,1);loop(1048576,delay,(void *)0,0);}
 int r=RT_OPEN((struct inode *)ctx[0],(struct file *)ctx[1]);
 if(!(((struct file *)ctx[1])->f_mode & 4194304U))__sync_fetch_and_add(&open.bad,1);
 if(!r)__sync_fetch_and_add(&open.zero,1);else __sync_fetch_and_add(&open.nonzero,1);
 if(held){open.last=RT_VERSION;__sync_fetch_and_add(&open.held_completed,1);}
 __sync_fetch_and_add(&open.completed,1);return r;
}
#else
extern unsigned d_op_flags(const struct dentry_operations *);
extern void vm_stat_account(struct mm_struct *,unsigned long,long);
#ifdef RT_BUSYBOX_LOAD
extern unsigned __accumulate_pelt_segments(unsigned long long,unsigned,unsigned);
static struct rt_pelt_samples pelt_samples __attribute__((section(".data.pelt_samples")))={0};
/* Native-oracle observer only: the original Linux body has already returned. */
__attribute__((section("fexit/__accumulate_pelt_segments"),used)) long rt_pelt_observe(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(__builtin_memcmp(comm,"busybox",8))return 0;
 unsigned long long i=__sync_fetch_and_add(&pelt_samples.seen,1);
 if(i<RT_PELT_SAMPLES){struct rt_pelt_sample *r=&pelt_samples.records[i];
  r->periods=ctx[0];r->d1=(unsigned)ctx[1];r->d3=(unsigned)ctx[2];r->result=(unsigned)ctx[3];
  __sync_fetch_and_add(&r->complete,1);
 }
 return 0;
}
/* Pure scalar replay for the differential, separate from entry execution. */
__attribute__((section("syscall"),used)) int rt_pelt_replay(struct rt_pelt_sample *r)
{r->result=__accumulate_pelt_segments(r->periods,r->d1,r->d3);return 0;}
__attribute__((section("fentry/__accumulate_pelt_segments"),used)) long rt_pelt(unsigned long long *ctx)
{
 RECORD_BUSYBOX(pelt);__sync_fetch_and_add(&pelt.entered,1);
 unsigned r=__accumulate_pelt_segments(ctx[0],(unsigned)ctx[1],(unsigned)ctx[2]);
 if(r)__sync_fetch_and_add(&pelt.nonzero,1);else __sync_fetch_and_add(&pelt.zero,1);
 if(ctx[0])__sync_fetch_and_add(&pelt.work,1);
 __sync_fetch_and_add(&pelt.completed,1);return r;
}
#endif
#ifdef RT_BUSYBOX_SCHED
extern unsigned long long avg_vruntime(struct cfs_rq *);
extern int vruntime_eligible(struct cfs_rq *,unsigned long long);
__attribute__((section("fentry/avg_vruntime"),used)) long rt_avg(unsigned long long *ctx)
{
 RECORD_BUSYBOX(avg);__sync_fetch_and_add(&avg.entered,1);
 struct cfs_rq *rq=(struct cfs_rq *)ctx[0];unsigned long long old=rq->zero_vruntime;
 unsigned long long r=avg_vruntime(rq);
 if(r!=rq->zero_vruntime)__sync_fetch_and_add(&avg.bad,1);
 if(r!=old)__sync_fetch_and_add(&avg.work,1);
 if(r)__sync_fetch_and_add(&avg.nonzero,1);else __sync_fetch_and_add(&avg.zero,1);
 __sync_fetch_and_add(&avg.completed,1);return (long)r;
}
__attribute__((section("fentry/vruntime_eligible"),used)) long rt_eligible(unsigned long long *ctx)
{
 RECORD_BUSYBOX(eligible);__sync_fetch_and_add(&eligible.entered,1);
 int r=vruntime_eligible((struct cfs_rq *)ctx[0],ctx[1]);
 if(r!=0 && r!=1)__sync_fetch_and_add(&eligible.bad,1);
 if(r)__sync_fetch_and_add(&eligible.nonzero,1);else __sync_fetch_and_add(&eligible.zero,1);
 __sync_fetch_and_add(&eligible.completed,1);return r;
}
#endif
#ifdef RT_BUSYBOX_EXEC
extern int bprm_stack_limits(struct linux_binprm *);
__attribute__((section("fentry/bprm_stack_limits"),used)) long rt_exec(unsigned long long *ctx)
{
 RECORD_BUSYBOX(exec);__sync_fetch_and_add(&exec.entered,1);
 unsigned tid=(unsigned)task_id();int held=0;
#ifndef RT_ANON_MEMBER
 for(unsigned i=0;i<RT_WORKERS;++i)if(setting.tids[i]==tid){held=1;break;}
#else
 (void)tid;
#endif
 if(held){exec.first=RT_VERSION;__sync_fetch_and_add(&exec.held_entered,1);loop(1048576,delay,(void *)0,0);}
 struct linux_binprm *bprm=(struct linux_binprm *)ctx[0];
 unsigned long old=bprm->argmin;int r=bprm_stack_limits(bprm);
 if(!r){__sync_fetch_and_add(&exec.zero,1);
  if(bprm->argmin>bprm->p)__sync_fetch_and_add(&exec.bad,1);
  if(bprm->argmin!=old)__sync_fetch_and_add(&exec.work,1);
 }else{__sync_fetch_and_add(&exec.nonzero,1);if(r!=-7)__sync_fetch_and_add(&exec.bad,1);}
 if(held){exec.last=RT_VERSION;__sync_fetch_and_add(&exec.held_completed,1);}
 __sync_fetch_and_add(&exec.completed,1);return r;
}
#endif
__attribute__((section("fentry/d_op_flags"),used)) long rt_ops(unsigned long long *ctx)
{
 RECORD_BUSYBOX(ops);__sync_fetch_and_add(&ops.entered,1);
 unsigned r=d_op_flags((const struct dentry_operations *)ctx[0]);
 if(r)__sync_fetch_and_add(&ops.nonzero,1);else __sync_fetch_and_add(&ops.zero,1);
 __sync_fetch_and_add(&ops.completed,1);return r;
}
__attribute__((section("fentry/vm_stat_account"),used)) long rt_flags(unsigned long long *ctx)
{
 RECORD_BUSYBOX(flags);__sync_fetch_and_add(&flags.entered,1);unsigned tid=(unsigned)task_id();int held=0;
#ifndef RT_BUSYBOX_EXEC
 if(ctx[2]==1)for(unsigned i=0;i<RT_WORKERS;++i)if(setting.tids[i]==tid){held=1;break;}
#else
 (void)tid;
#endif
 if(held){flags.first=RT_VERSION;__sync_fetch_and_add(&flags.held_entered,1);loop(1048576,delay,(void *)0,0);}
 struct mm_struct *mm=(struct mm_struct *)ctx[0];
 unsigned long old=mm->total_vm;
 vm_stat_account(mm,ctx[1],(long)ctx[2]);
 if(mm->total_vm!=old+ctx[2])__sync_fetch_and_add(&flags.bad,1);
 if(ctx[2])__sync_fetch_and_add(&flags.work,1);
 unsigned r=0;
 if(r)__sync_fetch_and_add(&flags.nonzero,1);else __sync_fetch_and_add(&flags.zero,1);
 if(held){flags.last=RT_VERSION;__sync_fetch_and_add(&flags.held_completed,1);}
 __sync_fetch_and_add(&flags.completed,1);return r;
}
#endif
char rt_license[] __attribute__((section("license"),used))="GPL";

/* Deliberately distinct from Linux; attachment ABI diagnostic only. */
__attribute__((section("fentry/__x64_sys_rseq"),used)) long rt_zero_control(unsigned long long *ctx)
{(void)ctx;return 0;}
