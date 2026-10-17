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
struct fixture {struct rq rq;struct sched_entity se[4];struct {struct sched_domain value;unsigned long span[BITS_TO_LONGS(NR_CPUS)];} domain;struct sched_group groups[2];struct balance_callback callback;unsigned long loads[3];U64 packet;};
static struct fixture objects[32];static unsigned char expected[sizeof(objects)],initial[sizeof(objects)];static U64 arguments[32][7][3],answers[32];static void *push_callback;static unsigned long *actual_avenrun;
static void prepare(unsigned slot,unsigned input){
 unsigned i,j;memset(objects,0,sizeof(objects));memset(arguments,0,sizeof(arguments));
 for(i=0;i<32;i++){
  struct fixture *o=&objects[i];o->domain.value.groups=&o->groups[0];o->groups[0].next=(input&2)?&o->groups[1]:&o->groups[0];o->groups[1].next=&o->groups[0];
  o->domain.value.flags=(input&4?SD_BALANCE_NEWIDLE:0)|(input&8?SD_WAKE_AFFINE:0);cpumask_clear(sched_domain_span(&o->domain.value));cpumask_set_cpu(0,sched_domain_span(&o->domain.value));if(input&1)cpumask_set_cpu(1,sched_domain_span(&o->domain.value));
  o->rq.balance_callback=input%3==0?NULL:input%3==1?&o->callback:push_callback;
  for(j=0;j<4;j++){o->se[j].vruntime=(input+1)*97+(j*31);o->se[j].min_vruntime=(input+1)*89+j*37;o->se[j].slice=(input+1)*100+j;o->se[j].min_slice=(input+1)*90+j;o->se[j].max_slice=(input+1)*110+j;}
  o->se[0].run_node.rb_left=&o->se[2].run_node;o->se[0].run_node.rb_right=&o->se[3].run_node;
  arguments[i][0][0]=(U64)&o->domain.value;arguments[i][1][0]=(U64)&o->rq;arguments[i][2][0]=(U64)&o->se[0].run_node;arguments[i][2][1]=(U64)&o->se[1].run_node;
  arguments[i][3][0]=(U64)o->loads;arguments[i][3][1]=(1ULL<<(input+2))-1;arguments[i][3][2]=input%8;
  arguments[i][4][0]=input%4;arguments[i][4][1]=(input/4)%4;arguments[i][5][0]=input%4;arguments[i][5][1]=(input/4)%4;arguments[i][6][0]=0;
 }
}
static U64 logical(unsigned slot,U64 value){if(slot!=1||!value)return value;if(value==(U64)push_callback)return 2;return (value-(U64)objects)%sizeof(struct fixture)+3;}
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
 if(cmd==STATE_RUN){struct trial r;U64 values[32]={0},begin,old_switches;unsigned long old_loads[3];struct rq *actual_rq;unsigned i;unsigned long flags;bool compiled;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.slot>=7||r.input>=16||r.direct>1||!r.repetitions||r.repetitions>32)return -EINVAL;
  mutex_lock(&publisher);preempt_disable();local_irq_save(flags);prepare(r.slot,r.input);actual_rq=this_rq();old_switches=actual_rq->nr_switches;memcpy(old_loads,actual_avenrun,sizeof(old_loads));if(r.slot==6)actual_rq->nr_switches=1000+17*r.input;if(r.slot==3){actual_avenrun[0]=12345;actual_avenrun[1]=67890;actual_avenrun[2]=54321;}compiled=resident&&!r.direct;memcpy(initial,objects,sizeof(objects));
  for(i=0;i<r.repetitions;i++)switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) case slot:CALL_##has_result(answers[i],static_call(native_##id) nvalues);break;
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
  r.byte_match=!memcmp(expected,objects,sizeof(objects));r.result=0;for(i=0;i<r.repetitions;i++){if(values[i]!=answers[i])r.byte_match=0;r.result+=logical(r.slot,values[i]);}
  memset(r.state,0,sizeof(r.state));r.state[0]=objects[0].loads[0];r.state[1]=objects[0].loads[1];r.state[2]=objects[0].loads[2];r.state[3]=objects[0].se[0].min_vruntime;r.state[4]=objects[0].se[1].min_vruntime;r.state[5]=objects[0].se[0].min_slice;r.state[6]=objects[0].se[0].max_slice;r.state[7]=objects[0].rq.balance_callback==NULL;
  if(r.slot==6)actual_rq->nr_switches=old_switches;if(r.slot==3)memcpy(actual_avenrun,old_loads,sizeof(old_loads));local_irq_restore(flags);preempt_enable();mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 return -ENOTTY;
}
static const struct file_operations ops={.unlocked_ioctl=command};static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-frontier-cost",.fops=&ops};
static int __init start(void){
 push_callback=(void *)kallsyms_lookup_name("balance_push_callback");actual_avenrun=(void *)kallsyms_lookup_name("avenrun");if(!push_callback||!actual_avenrun)return -ENOENT;
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) {void *p=(void*)kallsyms_lookup_name(name);if(!p)return -ENOENT;members[slot].native=p;original_##id(p);}
#include "members.h"
#undef MEMBER
 return misc_register(&device);
}
device_initcall(start);MODULE_LICENSE("GPL");
