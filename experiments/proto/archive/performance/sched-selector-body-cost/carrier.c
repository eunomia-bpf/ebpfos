// SPDX-License-Identifier: GPL-2.0-only
/* Native diagnostic callers only; actual entry publication belongs to RT. */
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/static_call.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/kallsyms.h>
#include <asm/tsc.h>
#include "../../../../../../../var/tmp/sc-native-inline-cr4-20261012/source/kernel/sched/sched.h"
#include "abi.h"
#include "layout.h"
#define PROG(p,n,t) (*(t *)((char *)(p)+PROG_##n))
#define AUX(p,n,t) (*(t *)((char *)PROG(p,aux,struct bpf_prog_aux *)+AUX_##n))
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer) \
 static noinline ret empty_b_##id bargs {return (ret)0;} \
 static noinline ret empty_n_##id nargs {return (ret)0;} \
 DEFINE_STATIC_CALL(bound_##id,empty_b_##id);DEFINE_STATIC_CALL(native_##id,empty_n_##id); \
 static void patch_##id(void *p){static_call_update(bound_##id,p);} \
 static void original_##id(void *p){static_call_update(native_##id,p);}
#include "members.h"
#undef MEMBER
static struct {const char *name;void (*patch)(void *);void *native,*empty;} members[]={
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer) {name,patch_##id,NULL,empty_b_##id},
#include "members.h"
#undef MEMBER
};
static struct bpf_prog *resident;static DEFINE_MUTEX(publisher);static U64 epoch;
struct fixture {struct rq rq;struct task_struct task;struct rq_flags flags;struct cfs_rq cfs;struct sched_entity nodes[255];U64 packet;unsigned nodes_count;};
static struct fixture object;static unsigned char expected[sizeof(object)];static void *native_arguments[7][2];
static void prepare(unsigned slot,unsigned input){
 static const unsigned counts[]={1,3,7,15,31,63,127,255};unsigned n=counts[input],i;memset(&object,0,sizeof(object));
 for(i=0;i<n;i++){struct rb_node **link=&object.cfs.tasks_timeline.rb_root.rb_node,*parent=NULL;while(*link){parent=*link;link=&parent->rb_right;}rb_link_node(&object.nodes[i].run_node,parent,link);rb_insert_color(&object.nodes[i].run_node,&object.cfs.tasks_timeline.rb_root);object.nodes[i].vruntime=i*1000;}
 object.cfs.tasks_timeline.rb_leftmost=&object.nodes[0].run_node;object.nodes_count=n;
 object.rq.idle=input%3==0?NULL:&object.task;object.rq.stop=input%3==0?NULL:&object.task;object.task.on_rq=input%3==2?TASK_ON_RQ_QUEUED:0;
 object.rq.cfs.load.weight=input%4==0?0:1048576;object.task.se.slice=(input+1)*1000000ULL;object.task.policy=input%2?SCHED_RR:SCHED_FIFO;
 for(i=0;i<7;i++){native_arguments[i][0]=i<3?(void *)&object.cfs:(void *)&object.rq;native_arguments[i][1]=i<5?(void *)&object.flags:(void *)&object.task;}
 object.packet=(U64)native_arguments[slot][0];
}
static bool pointer_result(unsigned slot){return slot<5;}
static U64 logical(unsigned slot,U64 value){if(!pointer_result(slot))return value;if(!value)return 0;if(value<(U64)&object||value>=(U64)&object+sizeof(object))return ~0ULL;return value-(U64)&object+1;}
static bool same_name(const char *loaded,const char *source){static const char hex[]="0123456789abcdef",prefix[]="__wk_btf_";if(!strcmp(loaded,source))return true;if(strncmp(loaded,prefix,sizeof(prefix)-1))return false;loaded+=sizeof(prefix)-1;for(;*source;source++,loaded+=2){unsigned char c=*source;if(!loaded[0]||!loaded[1]||loaded[0]!=hex[c>>4]||loaded[1]!=hex[c&15])return false;}return !*loaded;}
static bool contract(struct bpf_prog *parent,unsigned index,const char *name){const struct btf *b=AUX(parent,btf,struct btf *);struct bpf_func_info *info=AUX(parent,func_info,struct bpf_func_info *);struct bpf_prog **functions=AUX(parent,func,struct bpf_prog **);const struct btf_type *t;if(!b||!info||!functions||!index||index>=AUX(parent,func_cnt,u32)||index>=AUX(parent,func_info_cnt,u32))return false;t=btf_type_by_id(b,info[index].type_id);return t&&BTF_INFO_KIND(t->info)==BTF_KIND_FUNC&&BTF_INFO_VLEN(t->info)==BTF_FUNC_GLOBAL&&same_name(btf_name_by_offset(b,t->name_off),name)&&functions[index]->jited;}
static long command(struct file *file,unsigned cmd,unsigned long arg){
 if(cmd==STATE_BIND){struct binding r;struct bpf_prog *next=NULL,*old;void *targets[STATE_MAX];unsigned i;U64 begin;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.count!=ARRAY_SIZE(members))return -EINVAL;
  if(r.fd>=0){next=bpf_prog_get_type_dev(r.fd,BPF_PROG_TYPE_SYSCALL,false);if(IS_ERR(next))return PTR_ERR(next);for(i=0;i<r.count;i++)if(!contract(next,r.indexes[i],members[i].name)){bpf_prog_put(next);return -EINVAL;}}
  for(i=0;i<r.count;i++)targets[i]=next?PROG(AUX(next,func,struct bpf_prog **)[r.indexes[i]],bpf_func,void *):members[i].empty;
  /* Restore the compiled call sites to their own typed empty functions. */
  mutex_lock(&publisher);old=resident;begin=rdtsc_ordered();for(i=0;i<r.count;i++)members[i].patch(targets[i]);r.patch_ticks=rdtsc_ordered()-begin;r.tsc_khz=tsc_khz;r.epoch=++epoch;resident=next;if(old)bpf_prog_put(old);mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 if(cmd==STATE_RUN){struct trial r;U64 oracle=0,values[32]={0},begin;unsigned i;unsigned long flags;bool compiled;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.slot>=7||r.input>=8||r.direct>1||!r.repetitions||r.repetitions>32)return -EINVAL;
  mutex_lock(&publisher);preempt_disable();local_irq_save(flags);prepare(r.slot,r.input);compiled=resident&&!r.direct;
  switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer) case slot:oracle=(U64)static_call(native_##id) nvalues;break;
#include "members.h"
#undef MEMBER
  }
  memcpy(expected,&object,sizeof(object));
  switch(r.slot){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer) case slot: \
   if(compiled){begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++)values[i]=(U64)static_call(bound_##id) bvalues;r.ticks=rdtsc_ordered()-begin;} \
   else {begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++)values[i]=(U64)static_call(native_##id) nvalues;r.ticks=rdtsc_ordered()-begin;}break;
#include "members.h"
#undef MEMBER
  }
  r.byte_match=!memcmp(expected,&object,sizeof(object));r.result=0;for(i=0;i<r.repetitions;i++){if(values[i]!=oracle)r.byte_match=0;r.result+=logical(r.slot,values[i]);}
  memset(r.state,0,sizeof(r.state));r.state[0]=logical(r.slot,oracle);r.state[1]=object.nodes_count;r.state[2]=object.rq.cfs.load.weight;r.state[3]=object.task.se.slice;r.state[4]=object.task.policy;r.state[5]=object.task.on_rq;r.state[6]=logical(3,(U64)object.rq.idle);r.state[7]=logical(4,(U64)object.rq.stop);
  local_irq_restore(flags);preempt_enable();mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 return -ENOTTY;
}
static const struct file_operations ops={.unlocked_ioctl=command};static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-state-cost",.fops=&ops};
static int __init start(void){
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer) {void *p=(void*)kallsyms_lookup_name(name);if(!p)return -ENOENT;members[slot].native=p;original_##id(p);}
#include "members.h"
#undef MEMBER
 return misc_register(&device);
}
device_initcall(start);MODULE_LICENSE("GPL");
