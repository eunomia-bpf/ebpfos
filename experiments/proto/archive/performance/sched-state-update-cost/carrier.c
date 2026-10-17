// SPDX-License-Identifier: GPL-2.0-only
/* Timing callers only. RT owns publication at actual Linux entries. */
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/static_call.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/kallsyms.h>
#include <linux/completion.h>
#include <linux/sched/isolation.h>
#include <asm/tsc.h>
#include "../../../../../../../var/tmp/sc-native-inline-cr4-20261012/source/kernel/sched/sched.h"
#include <linux/sched/cpufreq.h>
#include <uapi/linux/sched/types.h>
#include "native_record.h"
#include "abi.h"
#include "layout.h"
#define PROG(p,n,t) (*(t *)((char *)(p)+PROG_##n))
#define AUX(p,n,t) (*(t *)((char *)PROG(p,aux,struct bpf_prog_aux *)+AUX_##n))
#define MEMBER(slot,id,name,ret,args,values,result,bits) \
 static noinline ret empty_##id args {return (ret)0;} \
 DEFINE_STATIC_CALL(bound_##id,empty_##id);DEFINE_STATIC_CALL(native_##id,empty_##id); \
 static void patch_##id(void *p){static_call_update(bound_##id,p);} \
 static void original_##id(void *p){static_call_update(native_##id,p);}
#include "members.h"
#undef MEMBER
static struct {const char *name;void (*patch)(void *);void *native;} members[]={
#define MEMBER(slot,id,name,ret,args,values,result,bits) {name,patch_##id,NULL},
#include "members.h"
#undef MEMBER
};
static struct bpf_prog *resident;
static DEFINE_MUTEX(publisher);
static U64 epoch;
/* Unshared native objects, never installed into task/runqueue/governor lists. */
union target {struct rq rq;struct sugov_cpu governor;struct task_struct task;struct sched_attr checked;};
struct fixture {union target target;struct sched_attr attr;};
static struct fixture objects[32];
static unsigned char expected[32][sizeof(struct fixture)];
static U64 arguments[8][16][3];
static const u64 runtimes[]={1000000,1000000,1000000,2000000,1024,0,1,~0ULL,100000,99999,100000000,100000001,4000000,1000000,1000000,1000000};
static const u64 deadlines[]={4000000,4000000,4000000,8000000,1000000,0,1000000,4000000,1000000,1000000,100000000,200000000,4000000,4000000,4000000,4000000};
static const u64 periods[]={0,4000000,8000000,16000000,1000000,0,1000000,0,1000000,2000000,100000000,200000000,0,4000000,8000000,16000000};
static const u32 boosts[]={0,128,128,256,512,1024,256,512,128,512,0,1024,512,1024,256,128};
static const u8 pending[]={0,1,0,0,1,0,0,1,1,0,0,1,0,0,1,0};
static const s64 elapsed[]={0,0,1,4000000,4000001,1,3999999,4000001,100,4000000,4000001,1,1,1,-1,1};
static unsigned int *native_dl_min,*native_dl_max;
static void *prepare(unsigned slot,unsigned input,unsigned index,size_t *size){
 struct fixture *o=&objects[index];struct sched_attr *a=&o->attr;struct task_struct *t=&o->target.task;
 memset(o,0,sizeof(*o));*size=sizeof(*o);
 a->size=sizeof(*a);a->sched_policy=SCHED_DEADLINE;a->sched_runtime=runtimes[input];
 a->sched_deadline=deadlines[input];a->sched_period=periods[input];
 a->sched_nice=(int)(input%5)*9-18;a->sched_flags=input==7?SCHED_FLAG_SUGOV:(input%3==0?SCHED_FLAG_RECLAIM:0);
 if(slot==0){struct rq *q=&o->target.rq;q->nr_running=input%8;q->nr_uninterruptible=input%3;q->calc_load_active=input%4==0?q->nr_running+q->nr_uninterruptible:input%5;}
 if(slot==1){struct rq *q=&o->target.rq;q->clock=1000000000ULL+input*10000000ULL;q->idle_stamp=q->clock-(input?input*1000:0);q->avg_idle=input%4==0?1000000:input*100;q->max_idle_balance_cost=input%4==1?0:10000;}
 if(slot==2||slot==3){struct sugov_cpu *s=&o->target.governor;s->cpu=0;s->last_update=1000000000ULL;s->iowait_boost=boosts[input];s->iowait_boost_pending=pending[input];s->util=256+input;s->bw_min=32;}
 if(slot==4)o->target.checked=*a;
 if(slot>=5){t->dl.dl_runtime=a->sched_runtime;t->dl.dl_deadline=a->sched_deadline;t->dl.dl_period=a->sched_period;t->dl.flags=a->sched_flags&SCHED_DL_FLAGS;t->static_prio=120;t->se.slice=1000000;
  if(slot==5)switch(input%5){case 1:t->dl.dl_runtime++;break;case 2:t->dl.dl_deadline++;break;case 3:t->dl.dl_period++;break;case 4:t->dl.flags^=SCHED_FLAG_RECLAIM;break;}
 }
 return &o->target;
}
static void state(unsigned slot,unsigned index,U64 *out){
 struct fixture *o=&objects[index];struct task_struct *t=&o->target.task;struct sched_attr *a=&o->attr;memset(out,0,8*sizeof(*out));
 if(slot==0){struct rq *q=&o->target.rq;out[0]=q->nr_running;out[1]=q->nr_uninterruptible;out[2]=q->calc_load_active;}
 if(slot==1){struct rq *q=&o->target.rq;out[0]=q->clock;out[1]=q->idle_stamp;out[2]=q->avg_idle;out[3]=q->max_idle_balance_cost;}
 if(slot==2||slot==3){struct sugov_cpu *s=&o->target.governor;out[0]=s->iowait_boost;out[1]=s->iowait_boost_pending;out[2]=s->last_update;out[3]=s->util;out[4]=s->bw_min;}
 if(slot==4){out[0]=a->sched_runtime;out[1]=a->sched_deadline;out[2]=a->sched_period;out[3]=a->sched_flags;out[4]=READ_ONCE(*native_dl_min);out[5]=READ_ONCE(*native_dl_max);}
 if(slot==5||slot==6){out[0]=t->dl.dl_runtime;out[1]=t->dl.dl_deadline;out[2]=t->dl.dl_period;out[3]=t->dl.flags;out[4]=t->dl.dl_bw;out[5]=t->dl.dl_density;}
 if(slot==7){out[0]=t->static_prio;out[1]=t->se.slice;out[2]=t->se.custom_slice;out[3]=a->sched_runtime;out[4]=(s64)a->sched_nice;out[5]=READ_ONCE(sysctl_sched_base_slice);}
}
static bool same_name(const char *loaded,const char *source){static const char hex[]="0123456789abcdef",prefix[]="__wk_btf_";if(!strcmp(loaded,source))return true;if(strncmp(loaded,prefix,sizeof(prefix)-1))return false;loaded+=sizeof(prefix)-1;for(;*source;source++,loaded+=2){unsigned char c=*source;if(!loaded[0]||!loaded[1]||loaded[0]!=hex[c>>4]||loaded[1]!=hex[c&15])return false;}return !*loaded;}
static bool contract(struct bpf_prog *parent,unsigned index,const char *name){const struct btf *b=AUX(parent,btf,struct btf *);struct bpf_func_info *info=AUX(parent,func_info,struct bpf_func_info *);struct bpf_prog **functions=AUX(parent,func,struct bpf_prog **);const struct btf_type *t;if(!b||!info||!functions||!index||index>=AUX(parent,func_cnt,u32)||index>=AUX(parent,func_info_cnt,u32))return false;t=btf_type_by_id(b,info[index].type_id);return t&&BTF_INFO_KIND(t->info)==BTF_KIND_FUNC&&BTF_INFO_VLEN(t->info)==BTF_FUNC_GLOBAL&&same_name(btf_name_by_offset(b,t->name_off),name)&&functions[index]->jited;}
static long command(struct file *file,unsigned cmd,unsigned long arg){
 if(cmd==STATE_BIND){struct binding r;struct bpf_prog *next=NULL,*old;void *targets[STATE_MAX];unsigned i;U64 begin;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.count!=ARRAY_SIZE(members))return -EINVAL;
  if(r.fd>=0){next=bpf_prog_get_type_dev(r.fd,BPF_PROG_TYPE_SYSCALL,false);if(IS_ERR(next))return PTR_ERR(next);for(i=0;i<r.count;i++)if(!contract(next,r.indexes[i],members[i].name)){bpf_prog_put(next);return -EINVAL;}}
  for(i=0;i<r.count;i++)targets[i]=next?PROG(AUX(next,func,struct bpf_prog **)[r.indexes[i]],bpf_func,void *):members[i].native;
  mutex_lock(&publisher);old=resident;begin=rdtsc_ordered();for(i=0;i<r.count;i++)members[i].patch(targets[i]);r.patch_ticks=rdtsc_ordered()-begin;r.tsc_khz=tsc_khz;r.epoch=++epoch;resident=next;if(old)bpf_prog_put(old);mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 if(cmd==STATE_RUN){struct trial r;unsigned i;unsigned long flags;U64 begin,sum=0,oracle=0;size_t size;void *object;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.slot>=ARRAY_SIZE(members)||r.input>=16||r.direct>1||!r.repetitions||r.repetitions>32)return -EINVAL;
  mutex_lock(&publisher);preempt_disable();local_irq_save(flags);
#define CALL_0(expression) do {expression;}while(0)
#define CALL_1(expression) do {value=(U64)(expression);}while(0)
  /* Fill independent native objects before the entire timing window. Each
   * source call sees the same input, including destructive completion tests. */
  for(i=0;i<r.repetitions;i++){U64 value=0;object=prepare(r.slot,r.input,i,&size);
   if(size>sizeof(expected[0])){local_irq_restore(flags);preempt_enable();mutex_unlock(&publisher);return -E2BIG;}
   switch(r.slot){
#define MEMBER(slot,id,name,ret,args,values,result,bits) case slot:CALL_##result(static_call(native_##id) values);break;
#include "members.h"
#undef MEMBER
   }oracle+=value;if(size)memcpy(expected[i],object,size);
  }
  {void *objects[32];U64 results[32]={0};
   for(i=0;i<r.repetitions;i++)objects[i]=prepare(r.slot,r.input,i,&size);
   switch(r.slot){
#define MEMBER(slot,id,name,ret,args,values,result,bits) case slot: \
    if(r.direct){begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++){U64 value=0;object=objects[i];CALL_##result(static_call(native_##id) values);results[i]=value;}r.ticks=rdtsc_ordered()-begin;} \
    else{begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++){U64 value=0;object=objects[i];CALL_##result(static_call(bound_##id) values);results[i]=value;}r.ticks=rdtsc_ordered()-begin;}break;
#include "members.h"
#undef MEMBER
   }
   r.byte_match=1;for(i=0;i<r.repetitions;i++){sum+=results[i];if(size&&memcmp(expected[i],objects[i],size))r.byte_match=0;}
  }
  if(sum!=oracle)r.byte_match=0;
  state(r.slot,r.repetitions-1,r.state);r.result=sum;local_irq_restore(flags);preempt_enable();mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;

#undef CALL_0
#undef CALL_1
 }
 return -ENOTTY;
}
static const struct file_operations ops={.unlocked_ioctl=command};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-state-cost",.fops=&ops};
static int __init start(void){
 native_dl_min=(void *)kallsyms_lookup_name("sysctl_sched_dl_period_min");native_dl_max=(void *)kallsyms_lookup_name("sysctl_sched_dl_period_max");if(!native_dl_min||!native_dl_max)return -ENOENT;
 unsigned i;for(i=0;i<16;i++){
  arguments[0][i][1]=i%2;arguments[2][i][1]=1000000000ULL+(u64)elapsed[i];arguments[2][i][2]=(i%4==0||i==9||i==10)?0:SCHED_CPUFREQ_IOWAIT;
  arguments[3][i][1]=arguments[2][i][1];arguments[3][i][2]=256*(1+i%4);
 }
#define MEMBER(slot,id,name,ret,args,values,result,bits) {void *p=(void*)kallsyms_lookup_name(name);if(!p)return -ENOENT;members[slot].native=p;original_##id(p);patch_##id(p);}
#include "members.h"
#undef MEMBER
 return misc_register(&device);
}
device_initcall(start);
MODULE_LICENSE("GPL");
