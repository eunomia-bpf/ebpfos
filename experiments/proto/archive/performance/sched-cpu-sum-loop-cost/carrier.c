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
static U64 arguments[32][4][3],answers[32];
static struct rq *actual[NR_CPUS];
struct counters {unsigned running;int iowait;U64 switches;};
static struct counters saved[NR_CPUS],seeded[NR_CPUS];
static void read_counters(struct counters *to){unsigned cpu;for_each_possible_cpu(cpu){to[cpu].running=actual[cpu]->nr_running;to[cpu].iowait=atomic_read(&actual[cpu]->nr_iowait);to[cpu].switches=actual[cpu]->nr_switches;}}
static void write_counters(const struct counters *from){unsigned cpu;for_each_possible_cpu(cpu){actual[cpu]->nr_running=from[cpu].running;atomic_set(&actual[cpu]->nr_iowait,from[cpu].iowait);actual[cpu]->nr_switches=from[cpu].switches;}}
static void prepare(unsigned input){unsigned cpu,i;for(i=0;i<32;i++)arguments[i][3][0]=input%num_possible_cpus();for_each_possible_cpu(cpu){seeded[cpu].running=(input&1)?(input+1)*(cpu+1):0;seeded[cpu].iowait=(input&2)?(input+7)*(cpu+3):0;seeded[cpu].switches=(input&4)?(1ULL<<40)+(input+3)*(cpu+11):(input+3)*(cpu+11);}}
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
 if(cmd==STATE_RUN){
  struct trial r;U64 values[32]={0},begin;unsigned i,cpu;unsigned long flags;bool compiled;struct counters after[NR_CPUS];
  if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;
  if(r.slot>=4||r.input>=16||r.direct>1||!r.repetitions||r.repetitions>32)return -EINVAL;
  mutex_lock(&publisher);preempt_disable();local_irq_save(flags);
  read_counters(saved);prepare(r.input);write_counters(seeded);compiled=resident&&!r.direct;
  for(i=0;i<r.repetitions;i++)switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) case slot:CALL_##has_result(answers[i],static_call(native_##id) nvalues);break;
#include "members.h"
#undef MEMBER
  }
  switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) case slot: \
   if(compiled){begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++)CALL_##has_result(values[i],static_call(bound_##id) bvalues);r.ticks=rdtsc_ordered()-begin;} \
   else {begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++)CALL_##has_result(values[i],static_call(native_##id) nvalues);r.ticks=rdtsc_ordered()-begin;}break;
#include "members.h"
#undef MEMBER
  }
  read_counters(after);r.byte_match=1;r.result=0;
  for_each_possible_cpu(cpu)if(memcmp(&seeded[cpu],&after[cpu],sizeof(struct counters)))r.byte_match=0;
  for(i=0;i<r.repetitions;i++){if(values[i]!=answers[i])r.byte_match=0;r.result+=values[i];}
  memset(r.state,0,sizeof(r.state));for_each_possible_cpu(cpu){r.state[0]+=seeded[cpu].running;r.state[1]+=(unsigned)seeded[cpu].iowait;r.state[2]+=seeded[cpu].switches;}
  r.state[3]=num_possible_cpus();r.state[4]=num_online_cpus();r.state[5]=cpumask_bits(cpu_possible_mask)[0];r.state[6]=cpumask_bits(cpu_online_mask)[0];r.state[7]=after[0].running;
  write_counters(saved);local_irq_restore(flags);preempt_enable();mutex_unlock(&publisher);
  return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 return -ENOTTY;
}
static const struct file_operations ops={.unlocked_ioctl=command};static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-cpu-sum-cost",.fops=&ops};
static int __init start(void){
 unsigned cpu;struct rq __percpu *runqueues=(void *)kallsyms_lookup_name("runqueues");
 if(!runqueues||num_online_cpus()!=1)return -EINVAL;
 for_each_possible_cpu(cpu)actual[cpu]=per_cpu_ptr(runqueues,cpu);
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) {void *p=(void*)kallsyms_lookup_name(name);if(!p)return -ENOENT;members[slot].native=p;original_##id(p);}
#include "members.h"
#undef MEMBER
 return misc_register(&device);
}
device_initcall(start);MODULE_LICENSE("GPL");
