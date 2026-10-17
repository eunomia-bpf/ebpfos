// SPDX-License-Identifier: GPL-2.0-only
/* Native diagnostic callers only; actual entry publication belongs to RT. */
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/static_call.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/kallsyms.h>
#include <linux/cpufreq.h>
#include <asm/ptrace.h>
#include <asm/tsc.h>
#include "../../../../../../../var/tmp/sc-native-inline-cr4-20261012/source/kernel/sched/sched.h"
#include "abi.h"
#include "layout.h"
#define PROG(p,n,t) (*(t *)((char *)(p)+PROG_##n))
#define AUX(p,n,t) (*(t *)((char *)PROG(p,aux,struct bpf_prog_aux *)+AUX_##n))
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) \
 static noinline ret empty_b_##id bargs {return (ret)0;} \
 static noinline ret empty_n_##id nargs {return (ret)0;} \
 DEFINE_STATIC_CALL(bound_##id,empty_b_##id);DEFINE_STATIC_CALL(native_##id,empty_n_##id); \
 static void patch_##id(void *p){static_call_update(bound_##id,p);} \
 static void original_##id(void *p){static_call_update(native_##id,p);}
#include "members.h"
#undef MEMBER
static struct {const char *name;void (*patch)(void *);void *native,*empty;} members[]={
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) {name,patch_##id,NULL,empty_b_##id},
#include "members.h"
#undef MEMBER
};
static struct bpf_prog *resident;static DEFINE_MUTEX(publisher);static U64 epoch;
struct fixture {struct rq rq;struct task_struct task;struct rq_flags flags;struct pt_regs regs;struct cpufreq_policy policy;struct cpumask mask;struct {struct sched_group value;unsigned long mask[BITS_TO_LONGS(NR_CPUS)];} group;struct {struct sched_group_capacity value;unsigned long mask[BITS_TO_LONGS(NR_CPUS)];} capacity;U64 packet;};
static struct fixture object;static unsigned char expected[sizeof(object)],initial[sizeof(object)];static U64 arguments[8][3];
static void prepare(unsigned slot,unsigned input){
 static const unsigned policies[]={SCHED_NORMAL,SCHED_FIFO,SCHED_RR,SCHED_BATCH,SCHED_IDLE,SCHED_DEADLINE,7,8,255,~0U,0,1,2,3,5,6};
 unsigned i,priority=(input*7)%MAX_RT_PRIO;memset(&object,0,sizeof(object));memset(arguments,0,sizeof(arguments));
 arguments[0][0]=input%4;arguments[0][1]=(input/4)%4;
 cpumask_clear(&object.mask);cpumask_set_cpu(input%4,&object.mask);if(input%3==0)cpumask_set_cpu(0,&object.mask);
#ifdef CONFIG_CPUMASK_OFFSTACK
 object.policy.cpus=&object.mask;
#else
 cpumask_copy(object.policy.cpus,&object.mask);
#endif
 object.policy.dvfs_possible_from_any_cpu=!!(input&1);arguments[1][0]=(U64)&object.policy;
 object.group.value.sgc=&object.capacity.value;object.group.value.next=&object.group.value;cpumask_clear(to_cpumask(object.capacity.value.cpumask));if(input!=15)cpumask_set_cpu(input%4,to_cpumask(object.capacity.value.cpumask));arguments[2][0]=(U64)&object.group.value;
 object.regs.di=policies[input];arguments[4][0]=(U64)&object.regs;arguments[5][0]=(U64)&object.regs;
 for(i=0;i<MAX_RT_PRIO;i++)INIT_LIST_HEAD(&object.rq.rt.active.queue[i]);bitmap_zero(object.rq.rt.active.bitmap,MAX_RT_PRIO+1);__set_bit(MAX_RT_PRIO,object.rq.rt.active.bitmap);INIT_LIST_HEAD(&object.task.rt.run_list);
 if(input%4){object.rq.rt.rt_nr_running=1;object.rq.rt.rt_queued=1;object.task.prio=priority;object.task.policy=SCHED_FIFO;object.task.on_rq=TASK_ON_RQ_QUEUED;list_add(&object.task.rt.run_list,&object.rq.rt.active.queue[priority]);__set_bit(priority,object.rq.rt.active.bitmap);}
 arguments[6][0]=(U64)&object.rq;arguments[6][1]=(U64)&object.flags;
 object.rq.clock_task=1000000000ULL+input*10000000ULL;object.task.se.exec_start=123+input;arguments[7][0]=(U64)&object.rq;arguments[7][1]=(U64)&object.task;arguments[7][2]=input&1;
 object.packet=arguments[slot][0];
}
static U64 logical(unsigned slot,U64 value){if(slot!=6)return value;if(!value)return 0;if(value<(U64)&object||value>=(U64)&object+sizeof(object))return ~0ULL;return value-(U64)&object+1;}
static bool same_name(const char *loaded,const char *source){static const char hex[]="0123456789abcdef",prefix[]="__wk_btf_";if(!strcmp(loaded,source))return true;if(strncmp(loaded,prefix,sizeof(prefix)-1))return false;loaded+=sizeof(prefix)-1;for(;*source;source++,loaded+=2){unsigned char c=*source;if(!loaded[0]||!loaded[1]||loaded[0]!=hex[c>>4]||loaded[1]!=hex[c&15])return false;}return !*loaded;}
static bool contract(struct bpf_prog *parent,unsigned index,const char *name){const struct btf *b=AUX(parent,btf,struct btf *);struct bpf_func_info *info=AUX(parent,func_info,struct bpf_func_info *);struct bpf_prog **functions=AUX(parent,func,struct bpf_prog **);const struct btf_type *t;if(!b||!info||!functions||!index||index>=AUX(parent,func_cnt,u32)||index>=AUX(parent,func_info_cnt,u32))return false;t=btf_type_by_id(b,info[index].type_id);return t&&BTF_INFO_KIND(t->info)==BTF_KIND_FUNC&&BTF_INFO_VLEN(t->info)==BTF_FUNC_GLOBAL&&same_name(btf_name_by_offset(b,t->name_off),name)&&functions[index]->jited;}
#define CALL_0(result,expression) do {expression;(result)=0;}while(0)
#define CALL_1(result,expression) do {(result)=(U64)(expression);}while(0)
static long command(struct file *file,unsigned cmd,unsigned long arg){
 if(cmd==STATE_BIND){struct binding r;struct bpf_prog *next=NULL,*old;void *targets[STATE_MAX];unsigned i;U64 begin;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.count!=ARRAY_SIZE(members))return -EINVAL;
  if(r.fd>=0){next=bpf_prog_get_type_dev(r.fd,BPF_PROG_TYPE_SYSCALL,false);if(IS_ERR(next))return PTR_ERR(next);for(i=0;i<r.count;i++)if(!contract(next,r.indexes[i],members[i].name)){bpf_prog_put(next);return -EINVAL;}}
  for(i=0;i<r.count;i++)targets[i]=next?PROG(AUX(next,func,struct bpf_prog **)[r.indexes[i]],bpf_func,void *):members[i].empty;
  /* Restore the compiled call sites to their own typed empty functions. */
  mutex_lock(&publisher);old=resident;begin=rdtsc_ordered();for(i=0;i<r.count;i++)members[i].patch(targets[i]);r.patch_ticks=rdtsc_ordered()-begin;r.tsc_khz=tsc_khz;r.epoch=++epoch;resident=next;if(old)bpf_prog_put(old);mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 if(cmd==STATE_RUN){struct trial r;U64 oracle=0,values[32]={0},begin;unsigned i;unsigned long flags;bool compiled;struct rq *actual_rq;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.slot>=8||r.input>=16||r.direct>1||!r.repetitions||r.repetitions>32)return -EINVAL;
  mutex_lock(&publisher);preempt_disable();local_irq_save(flags);prepare(r.slot,r.input);compiled=resident&&!r.direct;actual_rq=this_rq();if(r.slot==3)raw_spin_rq_lock(actual_rq);memcpy(initial,&object,sizeof(object));
  switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) case slot:CALL_##has_result(oracle,static_call(native_##id) nvalues);break;
#include "members.h"
#undef MEMBER
  }
  memcpy(expected,&object,sizeof(object));memcpy(&object,initial,sizeof(object));
  switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) case slot: \
   if(compiled){begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++)CALL_##has_result(values[i],static_call(bound_##id) bvalues);r.ticks=rdtsc_ordered()-begin;} \
   else {begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++)CALL_##has_result(values[i],static_call(native_##id) nvalues);r.ticks=rdtsc_ordered()-begin;}break;
#include "members.h"
#undef MEMBER
  }
  r.byte_match=!memcmp(expected,&object,sizeof(object));r.result=0;for(i=0;i<r.repetitions;i++){if(values[i]!=oracle)r.byte_match=0;r.result+=logical(r.slot,values[i]);}
  memset(r.state,0,sizeof(r.state));r.state[0]=logical(r.slot,oracle);r.state[1]=object.regs.di;r.state[2]=object.policy.dvfs_possible_from_any_cpu;r.state[3]=object.rq.rt.rt_nr_running;r.state[4]=object.task.prio;r.state[5]=object.rq.clock_task;r.state[6]=object.task.se.exec_start;r.state[7]=r.slot==3?actual_rq->nr_running:0;
  if(r.slot==3)raw_spin_rq_unlock(actual_rq);
  local_irq_restore(flags);preempt_enable();mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 return -ENOTTY;
}
static const struct file_operations ops={.unlocked_ioctl=command};static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-state-cost",.fops=&ops};
static int __init start(void){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) {void *p=(void*)kallsyms_lookup_name(name);if(!p)return -ENOENT;members[slot].native=p;original_##id(p);}
#include "members.h"
#undef MEMBER
 return misc_register(&device);
}
device_initcall(start);MODULE_LICENSE("GPL");
