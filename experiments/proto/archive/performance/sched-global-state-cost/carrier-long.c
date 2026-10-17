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
 DEFINE_STATIC_CALL(long_bound_##id,empty_b_##id);DEFINE_STATIC_CALL(long_native_##id,empty_n_##id); \
 static void patch_##id(void *p){static_call_update(long_bound_##id,p);} \
 static void original_##id(void *p){static_call_update(long_native_##id,p);}
#include "members.h"
#undef MEMBER
static struct {const char *name;void (*patch)(void *);void *native,*empty;} members[]={
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) {name,patch_##id,NULL,empty_b_##id},
#include "members.h"
#undef MEMBER
};
static struct bpf_prog *resident;static DEFINE_MUTEX(publisher);static U64 epoch;
struct fixture {unsigned long minimum,maximum;U64 packet;};
static struct fixture objects[256];static unsigned char expected[sizeof(objects)],initial[sizeof(objects)];
static U64 arguments[256][6][4],answers[256];
static struct rq *actual_rq;static struct root_domain *actual_rd;
static struct rq saved_rq,seeded_rq,expected_rq;
static int *force_poll;static unsigned int *scaling,*base_slice,*normalized_slice;static unsigned long *max_interval;
struct global_state {int poll;unsigned scaling,base,normalized;unsigned long interval;U64 cookie;};
static struct global_state saved_globals,seeded_globals,expected_globals;
static void read_globals(struct global_state *v){v->poll=*force_poll;v->scaling=*scaling;v->base=*base_slice;v->normalized=*normalized_slice;v->interval=*max_interval;v->cookie=actual_rd->visit_cookie;}
static void write_globals(const struct global_state *v){*force_poll=v->poll;*scaling=v->scaling;*base_slice=v->base;*normalized_slice=v->normalized;*max_interval=v->interval;actual_rd->visit_cookie=v->cookie;}
static void prepare(unsigned slot,unsigned input){
 unsigned i;memset(objects,0xa5,sizeof(objects));memset(arguments,0,sizeof(arguments));
 seeded_rq=saved_rq;seeded_globals=saved_globals;
 /* Only the offline CPU1 runqueue is seeded. All other CPUs remain offline. */
 if(slot==0){seeded_rq.avg_rt.util_avg=(input*37)%1024;seeded_rq.avg_dl.util_avg=(input*19)%512;seeded_rq.dl.running_bw=(input&4)?(1ULL<<40)+input*12345:input*12345;seeded_rq.rt.rt_queued=(input>>1)&1;seeded_rq.rt.rt_nr_running=(input>>2)&1;}
 if(slot==1){seeded_rq.curr=current;seeded_rq.idle=(input&1)?current:&init_task;seeded_rq.nr_running=(input>>1)&1;seeded_rq.ttwu_pending=(input>>2)&1;}
 if(slot==2)seeded_globals.cookie=1000+input;
 if(slot==3)seeded_globals.poll=1000+input;
 if(slot==4){seeded_globals.scaling=input%3;seeded_globals.base=(input&8)?0xffffffffU:700000+input*137;seeded_globals.normalized=123;}
 if(slot==5)seeded_globals.interval=12345+input;
 for(i=0;i<256;i++){
  static const unsigned long util[]={0,1,128,512,1023,1024,4096,~0UL-17};
  arguments[i][0][0]=1;arguments[i][0][1]=util[input%8];arguments[i][0][2]=(input&1)?(U64)&objects[i].minimum:0;arguments[i][0][3]=(input&2)?(U64)((input&8)&&(input&1)?&objects[i].minimum:&objects[i].maximum):0;
  arguments[i][1][0]=1;arguments[i][2][0]=1;arguments[i][2][1]=1000+input+(input&1);arguments[i][3][0]=input&1;
 }
 memcpy(actual_rq,&seeded_rq,sizeof(*actual_rq));write_globals(&seeded_globals);
}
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
  static U64 values[256];struct trial r;U64 begin;struct global_state after={};unsigned i;unsigned long flags;bool compiled;
  if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;
  if(r.slot>=6||r.input>=16||r.direct>1||!r.repetitions||r.repetitions>256)return -EINVAL;
  mutex_lock(&publisher);preempt_disable();local_irq_save(flags);
  memcpy(&saved_rq,actual_rq,sizeof(saved_rq));read_globals(&saved_globals);prepare(r.slot,r.input);memcpy(initial,objects,sizeof(objects));compiled=resident&&!r.direct;
  for(i=0;i<r.repetitions;i++)switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) case slot:CALL_##has_result(answers[i],static_call(long_native_##id) nvalues);break;
#include "members.h"
#undef MEMBER
  }
  memcpy(&expected_rq,actual_rq,sizeof(expected_rq));read_globals(&expected_globals);memcpy(expected,objects,sizeof(objects));memcpy(objects,initial,sizeof(objects));memcpy(actual_rq,&seeded_rq,sizeof(*actual_rq));write_globals(&seeded_globals);
  switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) case slot: \
   if(compiled){begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++)CALL_##has_result(values[i],static_call(long_bound_##id) bvalues);r.ticks=rdtsc_ordered()-begin;} \
   else {begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++)CALL_##has_result(values[i],static_call(long_native_##id) nvalues);r.ticks=rdtsc_ordered()-begin;}break;
#include "members.h"
#undef MEMBER
  }
  read_globals(&after);r.byte_match=!memcmp(&expected_rq,actual_rq,sizeof(expected_rq))&&!memcmp(&expected_globals,&after,sizeof(after))&&!memcmp(expected,objects,sizeof(objects));r.result=0;
  for(i=0;i<r.repetitions;i++){if(values[i]!=answers[i])r.byte_match=0;r.result+=values[i];}
  memset(r.state,0,sizeof(r.state));if(r.slot==0){r.state[0]=objects[0].minimum;r.state[1]=objects[0].maximum;}if(r.slot==1){r.state[0]=actual_rq->curr==actual_rq->idle;r.state[1]=actual_rq->nr_running;r.state[2]=actual_rq->ttwu_pending;}if(r.slot==2)r.state[2]=after.cookie;if(r.slot==3)r.state[3]=after.poll;if(r.slot==4)r.state[4]=after.normalized;if(r.slot==5)r.state[5]=after.interval;r.state[6]=num_possible_cpus();r.state[7]=num_online_cpus();
  memcpy(actual_rq,&saved_rq,sizeof(*actual_rq));write_globals(&saved_globals);local_irq_restore(flags);preempt_enable();mutex_unlock(&publisher);
  return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 return -ENOTTY;
}
static const struct file_operations ops={.unlocked_ioctl=command};static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-global-long-cost",.fops=&ops};
static int __init long_start(void){
 struct rq __percpu *runqueues=(void *)kallsyms_lookup_name("runqueues");
 if(!runqueues||num_online_cpus()!=1||!cpu_possible(1)||cpu_online(1))return -EINVAL;
 actual_rq=per_cpu_ptr(runqueues,1);actual_rd=actual_rq->rd;if(!actual_rd)return -EINVAL;
 force_poll=(void *)kallsyms_lookup_name("cpu_idle_force_poll");scaling=(void *)kallsyms_lookup_name("sysctl_sched_tunable_scaling");base_slice=(void *)kallsyms_lookup_name("sysctl_sched_base_slice");normalized_slice=(void *)kallsyms_lookup_name("normalized_sysctl_sched_base_slice");max_interval=(void *)kallsyms_lookup_name("max_load_balance_interval");if(!force_poll||!scaling||!base_slice||!normalized_slice||!max_interval)return -ENOENT;
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) {void *p=(void*)kallsyms_lookup_name(name);if(!p)return -ENOENT;members[slot].native=p;original_##id(p);}
#include "members.h"
#undef MEMBER
 return misc_register(&device);
}
device_initcall(long_start);MODULE_LICENSE("GPL");
