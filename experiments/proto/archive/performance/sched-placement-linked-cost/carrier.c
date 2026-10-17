// SPDX-License-Identifier: GPL-2.0-only
/* Native diagnostic callers only; actual entry publication belongs to RT. */
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/static_call.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/kallsyms.h>
#include <linux/sched/cputime.h>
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

struct fixture {struct cfs_rq cfs;struct sched_entity se,curr;struct task_cputime time;u64 u,s;};
static struct fixture objects[32],initial[32],expected[32];
static U64 arguments[32][2][4];
static unsigned long (*lock_fn)(void *);
static void (*unlock_fn)(void *,unsigned long);
struct case_time {u64 u,s,rtime,pu,ps;};
static const struct case_time time_cases[]={
 {1,13,0,0,0},{4096,0,8192,0,0},{0,4096,8192,0,0},
 {12345,6789,1234567,0,0},{0xffffffffULL,1,0xffffffffULL,0,0},
 {1ULL<<36,1ULL<<36,1ULL<<20,0,0},{1ULL<<40,1ULL<<40,1ULL<<42,0,0},
 {12345,6789,1234567,800000,1},{1ULL<<61,1ULL<<61,1ULL<<62,0,0}};
static void prepare(unsigned input){unsigned i;const struct case_time *t=&time_cases[input%ARRAY_SIZE(time_cases)];memset(objects,0,sizeof(objects));memset(arguments,0,sizeof(arguments));for(i=0;i<32;i++){
 struct fixture *o=&objects[i];bool empty=input==0;long weight=empty?0:1024+(input%4)*1024;
 o->cfs.zero_vruntime=100000+i;o->cfs.sum_weight=weight;o->cfs.sum_w_vruntime=(input&1?-37L:53L)*weight;o->cfs.nr_queued=empty?0:4;o->cfs.sum_shift=(input>>2)%3;
 o->cfs.curr=(input&2)?&o->curr:NULL;o->curr.load.weight=1048576;o->curr.on_rq=(input>>2)&1;o->curr.vruntime=o->cfs.zero_vruntime+17;
 o->se.load.weight=(input&8)?16777216:1048576;o->se.custom_slice=(input>>1)&1;o->se.slice=700000+input*137;o->se.vlag=empty?0:(input&1?-23:41);o->se.rel_deadline=(input>>2)&1;o->se.deadline=1000+input;
 o->time.utime=t->u;o->time.stime=t->s;o->time.sum_exec_runtime=t->rtime;
 arguments[i][0][0]=(U64)&o->cfs;arguments[i][0][1]=(U64)&o->se;arguments[i][0][2]=(input&1)?524288:0;
 arguments[i][1][0]=(U64)&o->time;arguments[i][1][1]=(U64)&current->prev_cputime;arguments[i][1][2]=(U64)&o->u;arguments[i][1][3]=(U64)&o->s;
 }memcpy(initial,objects,sizeof(objects));}
static void seed_prev(unsigned input){unsigned long f=lock_fn(&current->prev_cputime.lock);const struct case_time *t=&time_cases[input%ARRAY_SIZE(time_cases)];current->prev_cputime.utime=t->pu;current->prev_cputime.stime=t->ps;unlock_fn(&current->prev_cputime.lock,f);}
static bool same_name(const char *loaded,const char *source){static const char hex[]="0123456789abcdef",prefix[]="__wk_btf_";if(!strcmp(loaded,source))return true;if(strncmp(loaded,prefix,sizeof(prefix)-1))return false;loaded+=sizeof(prefix)-1;for(;*source;source++,loaded+=2){unsigned char c=*source;if(!loaded[0]||!loaded[1]||loaded[0]!=hex[c>>4]||loaded[1]!=hex[c&15])return false;}return !*loaded;}
static bool contract(struct bpf_prog *parent,unsigned index,const char *name){const struct btf *b=AUX(parent,btf,struct btf *);struct bpf_func_info *info=AUX(parent,func_info,struct bpf_func_info *);struct bpf_prog **functions=AUX(parent,func,struct bpf_prog **);const struct btf_type *t;if(!b||!info||!functions||!index||index>=AUX(parent,func_cnt,u32)||index>=AUX(parent,func_info_cnt,u32))return false;t=btf_type_by_id(b,info[index].type_id);return t&&BTF_INFO_KIND(t->info)==BTF_KIND_FUNC&&BTF_INFO_VLEN(t->info)==BTF_FUNC_GLOBAL&&same_name(btf_name_by_offset(b,t->name_off),name)&&functions[index]->jited;}

static long command(struct file *file,unsigned cmd,unsigned long arg){
 if(cmd==STATE_BIND){struct binding r;struct bpf_prog *next=NULL,*old;void *targets[STATE_MAX];unsigned i;U64 begin;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.count!=ARRAY_SIZE(members))return -EINVAL;
  if(r.fd>=0){next=bpf_prog_get_type_dev(r.fd,BPF_PROG_TYPE_SYSCALL,false);if(IS_ERR(next))return PTR_ERR(next);for(i=0;i<r.count;i++)if(!contract(next,r.indexes[i],members[i].name)){bpf_prog_put(next);return -EINVAL;}}
  for(i=0;i<r.count;i++)targets[i]=next?PROG(AUX(next,func,struct bpf_prog **)[r.indexes[i]],bpf_func,void *):members[i].empty;
  /* Restore the compiled call sites to their own typed empty functions. */
  mutex_lock(&publisher);old=resident;begin=rdtsc_ordered();for(i=0;i<r.count;i++)members[i].patch(targets[i]);r.patch_ticks=rdtsc_ordered()-begin;r.tsc_khz=tsc_khz;r.epoch=++epoch;resident=next;if(old)bpf_prog_put(old);mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }

 if(cmd==STATE_RUN){struct trial r;unsigned i;unsigned long flags,inner;u64 old_u,old_s,expect_u,expect_s,begin;bool compiled;
 if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.slot>=2||r.input>=16||r.direct>1||!r.repetitions||r.repetitions>32)return -EINVAL;
 mutex_lock(&publisher);preempt_disable();local_irq_save(flags);inner=lock_fn(&current->prev_cputime.lock);old_u=current->prev_cputime.utime;old_s=current->prev_cputime.stime;unlock_fn(&current->prev_cputime.lock,inner);
 prepare(r.input);compiled=resident&&!r.direct;
 for(i=0;i<r.repetitions;i++){if(r.slot)seed_prev(r.input);switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) case slot:static_call(native_##id) nvalues;break;
#include "members.h"
#undef MEMBER
 }}
 expect_u=current->prev_cputime.utime;expect_s=current->prev_cputime.stime;memcpy(expected,objects,sizeof(objects));memcpy(objects,initial,sizeof(objects));r.ticks=0;
 for(i=0;i<r.repetitions;i++){if(r.slot)seed_prev(r.input);switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) case slot:if(compiled){begin=rdtsc_ordered();static_call(bound_##id) bvalues;r.ticks+=rdtsc_ordered()-begin;}else{begin=rdtsc_ordered();static_call(native_##id) nvalues;r.ticks+=rdtsc_ordered()-begin;}break;
#include "members.h"
#undef MEMBER
 }}
 r.byte_match=!memcmp(expected,objects,sizeof(objects))&&(!r.slot||(current->prev_cputime.utime==expect_u&&current->prev_cputime.stime==expect_s));r.result=0;memset(r.state,0,sizeof(r.state));
 if(!r.slot){r.state[0]=objects[0].se.vruntime;r.state[1]=objects[0].se.deadline;r.state[2]=objects[0].se.slice;r.state[3]=objects[0].se.rel_deadline;r.state[4]=objects[0].cfs.zero_vruntime;r.state[5]=objects[0].cfs.sum_w_vruntime;}
 else{for(i=0;i<r.repetitions;i++)r.result+=objects[i].u+objects[i].s;r.state[0]=objects[0].u;r.state[1]=objects[0].s;r.state[2]=current->prev_cputime.utime;r.state[3]=current->prev_cputime.stime;}
 inner=lock_fn(&current->prev_cputime.lock);current->prev_cputime.utime=old_u;current->prev_cputime.stime=old_s;unlock_fn(&current->prev_cputime.lock,inner);local_irq_restore(flags);preempt_enable();mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;}
 return -ENOTTY;}
static const struct file_operations ops={.unlocked_ioctl=command};static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-placement-cost",.fops=&ops};
static int __init placement_start(void){
 lock_fn=(void *)kallsyms_lookup_name("_raw_spin_lock_irqsave");unlock_fn=(void *)kallsyms_lookup_name("_raw_spin_unlock_irqrestore");if(!lock_fn||!unlock_fn)return -ENOENT;
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) {void *p=(void *)kallsyms_lookup_name(name);if(!p)return -ENOENT;members[slot].native=p;original_##id(p);}
#include "members.h"
#undef MEMBER
 return misc_register(&device);}
device_initcall(placement_start);MODULE_LICENSE("GPL");
