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
struct fixture {struct rq rq;struct task_struct task;struct rq_flags flags;struct root_domain rd;struct cpupri cp;struct cpumask masks[CPUPRI_NR_PRIORITIES],lowest;U64 packet;};
static struct fixture objects[32];static unsigned char expected[sizeof(objects)],initial[sizeof(objects)];static U64 arguments[32][3][3];
static void prepare(unsigned slot,unsigned input){
 static const int prios[]={99,98,90,75,50,25,1,0,100,-1,98,50,0,100,1,99};
 unsigned i,j;memset(objects,0,sizeof(objects));memset(arguments,0,sizeof(arguments));
 for(i=0;i<32;i++){
  struct fixture *o=&objects[i];o->rq.stop=input%4==0?NULL:&o->task;o->task.on_rq=input%3?TASK_ON_RQ_QUEUED:0;
  atomic_set(&o->rd.refcount,1+input);o->task.prio=prios[input];cpumask_clear(&o->task.cpus_mask);cpumask_set_cpu(input%4,&o->task.cpus_mask);if(input%2)cpumask_set_cpu(0,&o->task.cpus_mask);
  for(j=0;j<CPUPRI_NR_PRIORITIES;j++){
#ifdef CONFIG_CPUMASK_OFFSTACK
   o->cp.pri_to_cpu[j].mask=&o->masks[j];
#endif
   cpumask_clear(o->cp.pri_to_cpu[j].mask);atomic_set(&o->cp.pri_to_cpu[j].count,0);
  }
  if(input%4){unsigned bucket=input%4==1?0:input%4==2?20:98;atomic_set(&o->cp.pri_to_cpu[bucket].count,1);cpumask_set_cpu(input%4,o->cp.pri_to_cpu[bucket].mask);}
  arguments[i][0][0]=(U64)&o->rq;arguments[i][0][1]=(U64)&o->task;arguments[i][0][2]=(U64)&o->flags;
  arguments[i][1][0]=(U64)&o->rd;
  arguments[i][2][0]=(U64)&o->cp;arguments[i][2][1]=(U64)&o->task;arguments[i][2][2]=input%3?(U64)&o->lowest:0;
  o->packet=arguments[i][slot][0];
 }
}
static U64 logical(unsigned slot,U64 value){return value;}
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
 if(cmd==STATE_RUN){struct trial r;U64 oracle=0,values[32]={0},begin;unsigned i;unsigned long flags;bool compiled;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.slot>=3||r.input>=16||r.direct>1||!r.repetitions||r.repetitions>32)return -EINVAL;
  mutex_lock(&publisher);preempt_disable();local_irq_save(flags);prepare(r.slot,r.input);compiled=resident&&!r.direct;memcpy(initial,objects,sizeof(objects));
  for(i=0;i<r.repetitions;i++)switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) case slot:CALL_##has_result(oracle,static_call(native_##id) nvalues);break;
#include "members.h"
#undef MEMBER
  }
  memcpy(expected,objects,sizeof(objects));memcpy(objects,initial,sizeof(objects));
  switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) case slot: \
   if(compiled){begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++)CALL_##has_result(values[i],static_call(bound_##id) bvalues);r.ticks=rdtsc_ordered()-begin;} \
   else {begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++)CALL_##has_result(values[i],static_call(native_##id) nvalues);r.ticks=rdtsc_ordered()-begin;}break;
#include "members.h"
#undef MEMBER
  }
  r.byte_match=!memcmp(expected,objects,sizeof(objects));r.result=0;for(i=0;i<r.repetitions;i++){if(values[i]!=oracle)r.byte_match=0;r.result+=logical(r.slot,values[i]);}
  memset(r.state,0,sizeof(r.state));r.state[0]=oracle;r.state[1]=objects[0].task.prio;r.state[2]=objects[0].task.on_rq;r.state[3]=atomic_read(&objects[0].rd.refcount);r.state[4]=cpumask_bits(&objects[0].lowest)[0];r.state[5]=cpumask_bits(&objects[0].task.cpus_mask)[0];r.state[6]=objects[0].rq.stop!=NULL;r.state[7]=r.input;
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
