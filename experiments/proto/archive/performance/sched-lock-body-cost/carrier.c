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

/* Valid, independent native C runqueues; never installed into the scheduler. */
struct fixture {struct rq first,second;spinlock_t held;U64 packet;};
static struct fixture objects[32],expected[32];
static U64 arguments[32][5][4],answers[32];
static void prepare(unsigned slot,unsigned input,unsigned count){unsigned i;memset(objects,0,sizeof(objects));memset(arguments,0,sizeof(arguments));for(i=0;i<count;i++){
 struct rq *a=&objects[i].first,*b=&objects[i].second;raw_spin_lock_init(&a->__lock);raw_spin_lock_init(&b->__lock);spin_lock_init(&objects[i].held);
 a->cpu=(input&4)?2:1;b->cpu=(input&4)?1:2;a->clock_update_flags=0xa5a50000U|input;b->clock_update_flags=0x5a5aff00U|input;
 arguments[i][0][0]=(U64)a;arguments[i][0][1]=input&1;arguments[i][1][0]=(U64)a;
 switch(input&3){case 0:arguments[i][2][0]=(U64)a;arguments[i][2][1]=(U64)a;break;case 1:arguments[i][2][0]=(U64)a;arguments[i][2][1]=(U64)b;break;case 2:arguments[i][2][0]=(U64)b;arguments[i][2][1]=(U64)a;break;case 3:arguments[i][2][0]=(U64)b;arguments[i][2][1]=(U64)b;break;}
 arguments[i][3][0]=(U64)&objects[i].held;arguments[i][4][0]=(U64)current;
 if(slot==1&&(input&1))raw_spin_lock(&a->__lock);if(slot==3)spin_lock(&objects[i].held);
 }}
static void cleanup(unsigned slot,unsigned count){unsigned i;for(i=0;i<count;i++){
 if(slot==0||slot==1)raw_spin_unlock(&objects[i].first.__lock);
 if(slot==2){struct rq *a=(void *)arguments[i][2][0],*b=(void *)arguments[i][2][1];raw_spin_unlock(&a->__lock);if(a!=b)raw_spin_unlock(&b->__lock);}
 if(slot==3)spin_unlock(&objects[i].held);
 }}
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

 if(cmd==STATE_RUN){struct trial r;U64 values[32]={0},begin;unsigned i,before,oracle_depth,actual_depth;unsigned long flags;bool compiled;
 if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.slot>=5||r.input>=16||r.direct>1||!r.repetitions||r.repetitions>32)return -EINVAL;
 mutex_lock(&publisher);preempt_disable();local_irq_save(flags);before=preempt_count();prepare(r.slot,r.input,r.repetitions);compiled=resident&&!r.direct;
 for(i=0;i<r.repetitions;i++)switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) case slot:CALL_##has_result(answers[i],static_call(native_##id) nvalues);break;
#include "members.h"
#undef MEMBER
 }
 oracle_depth=preempt_count()-before;memcpy(expected,objects,sizeof(objects));cleanup(r.slot,r.repetitions);if(preempt_count()!=before)BUG();prepare(r.slot,r.input,r.repetitions);
 switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) case slot:if(compiled){begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++)CALL_##has_result(values[i],static_call(bound_##id) bvalues);r.ticks=rdtsc_ordered()-begin;}else{begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++)CALL_##has_result(values[i],static_call(native_##id) nvalues);r.ticks=rdtsc_ordered()-begin;}break;
#include "members.h"
#undef MEMBER
 }
 actual_depth=preempt_count()-before;r.byte_match=!memcmp(expected,objects,sizeof(objects))&&actual_depth==oracle_depth;r.result=0;for(i=0;i<r.repetitions;i++){if(values[i]!=answers[i])r.byte_match=0;r.result+=values[i];}memset(r.state,0,sizeof(r.state));r.state[0]=answers[0];r.state[1]=values[0];r.state[2]=oracle_depth;r.state[3]=actual_depth;r.state[4]=objects[0].first.clock_update_flags;r.state[5]=objects[0].second.clock_update_flags;r.state[6]=raw_spin_is_locked(&objects[0].first.__lock);r.state[7]=raw_spin_is_locked(&objects[0].second.__lock);
 cleanup(r.slot,r.repetitions);if(preempt_count()!=before)BUG();local_irq_restore(flags);preempt_enable();mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;}
 return -ENOTTY;}
static const struct file_operations ops={.unlocked_ioctl=command};static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-lock-cost",.fops=&ops};
static int __init initializer_start(void){
 if(num_online_cpus()!=1)return -EINVAL;
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) {void *p=(void *)kallsyms_lookup_name(name);if(!p)return -ENOENT;members[slot].native=p;original_##id(p);}
#include "members.h"
#undef MEMBER
 return misc_register(&device);}
device_initcall(initializer_start);MODULE_LICENSE("GPL");
