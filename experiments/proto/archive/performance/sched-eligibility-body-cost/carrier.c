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
/* Private native C objects; neither scheduler entries nor globals are changed. */
struct fixture {struct cfs_rq rq;struct sched_entity entity;};
static struct fixture objects[32];
static unsigned char expected[32][sizeof(struct fixture)];
struct input {s64 key,avg;u64 load,entity_weight;s64 entity_key;unsigned shift,present,on_rq;};
static const struct input inputs[]={
 {0,0,0,0,0,0,0,0},{1,0,1,0,0,0,0,0},{-1,0,1,0,0,0,0,0},
 {127,127,1,0,0,0,0,0},{128,127,1,0,0,0,0,0},{-127,-127,1,0,0,0,0,0},
 {-128,-127,1,0,0,0,0,0},{0,-1,0,0,0,0,0,0},{64,1024,16,0,0,0,0,0},
 {65,1024,16,0,0,0,0,0},{2147483647LL,9223372036854775807LL,2147483647,0,0,0,0,0},
 {-2147483648LL,(-9223372036854775807LL-1),2147483647,0,0,0,0,0},
 {4294967296LL,0,4294967296ULL,0,0,0,0,0},{-4294967296LL,0,4294967296ULL,0,0,0,0,0},
 {9223372036854775807LL,9223372036854775807LL,2,0,0,0,0,0},
 {(-9223372036854775807LL-1),(-9223372036854775807LL-1),2,0,0,0,0,0},
 {1,0,16,1024,9,0,1,0},{10,128,16,1024,10,0,1,1},
 {-10,-128,16,1024,-10,0,1,1},{12,0,16,1048576,12,10,1,1},
 {1,0,16,1,2,63,1,1},{100,0,16,2,100,0,1,1},
 {-1,0,16,1024,1,0,1,1},{2001,0,1099511627776ULL,1048576,2000,0,1,1}
};
static U64 queries[ARRAY_SIZE(inputs)];
static void *prepare(unsigned slot,unsigned input,unsigned index,size_t *size){
 struct fixture *o=&objects[index];const struct input *c=&inputs[input];
 memset(o,0,sizeof(*o));init_cfs_rq(&o->rq);o->rq.zero_vruntime=1000;
 o->rq.sum_weight=c->load;o->rq.sum_w_vruntime=c->avg;o->rq.sum_shift=c->shift;
 o->entity.load.weight=c->entity_weight;o->entity.vruntime=1000+(u64)c->entity_key;
 o->entity.on_rq=c->on_rq;o->rq.curr=c->present?&o->entity:NULL;
 *size=sizeof(*o);return &o->rq;
}
static void state(unsigned slot,unsigned index,U64 *out){
 struct fixture *o=&objects[index];memset(out,0,8*sizeof(*out));
 out[0]=o->rq.sum_weight;out[1]=o->rq.sum_w_vruntime;out[2]=o->rq.zero_vruntime;
 out[3]=o->rq.curr==&o->entity;out[4]=o->entity.on_rq;out[5]=o->entity.load.weight;
 out[6]=o->entity.vruntime;out[7]=o->rq.sum_shift;
}
static bool same_name(const char *loaded,const char *source){static const char hex[]="0123456789abcdef",prefix[]="__wk_btf_";if(!strcmp(loaded,source))return true;if(strncmp(loaded,prefix,sizeof(prefix)-1))return false;loaded+=sizeof(prefix)-1;for(;*source;source++,loaded+=2){unsigned char c=*source;if(!loaded[0]||!loaded[1]||loaded[0]!=hex[c>>4]||loaded[1]!=hex[c&15])return false;}return !*loaded;}
static bool contract(struct bpf_prog *parent,unsigned index,const char *name){const struct btf *b=AUX(parent,btf,struct btf *);struct bpf_func_info *info=AUX(parent,func_info,struct bpf_func_info *);struct bpf_prog **functions=AUX(parent,func,struct bpf_prog **);const struct btf_type *t;if(!b||!info||!functions||!index||index>=AUX(parent,func_cnt,u32)||index>=AUX(parent,func_info_cnt,u32))return false;t=btf_type_by_id(b,info[index].type_id);return t&&BTF_INFO_KIND(t->info)==BTF_KIND_FUNC&&BTF_INFO_VLEN(t->info)==BTF_FUNC_GLOBAL&&same_name(btf_name_by_offset(b,t->name_off),name)&&functions[index]->jited;}
static long command(struct file *file,unsigned cmd,unsigned long arg){
 if(cmd==STATE_BIND){struct binding r;struct bpf_prog *next=NULL,*old;void *targets[STATE_MAX];unsigned i;U64 begin;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.count!=ARRAY_SIZE(members))return -EINVAL;
  if(r.fd>=0){next=bpf_prog_get_type_dev(r.fd,BPF_PROG_TYPE_SYSCALL,false);if(IS_ERR(next))return PTR_ERR(next);for(i=0;i<r.count;i++)if(!contract(next,r.indexes[i],members[i].name)){bpf_prog_put(next);return -EINVAL;}}
  for(i=0;i<r.count;i++)targets[i]=next?PROG(AUX(next,func,struct bpf_prog **)[r.indexes[i]],bpf_func,void *):members[i].native;
  mutex_lock(&publisher);old=resident;begin=rdtsc_ordered();for(i=0;i<r.count;i++)members[i].patch(targets[i]);r.patch_ticks=rdtsc_ordered()-begin;r.tsc_khz=tsc_khz;r.epoch=++epoch;resident=next;if(old)bpf_prog_put(old);mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 if(cmd==STATE_RUN){struct trial r;unsigned i;unsigned long flags;U64 begin,sum=0,oracle=0;size_t size;void *object;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.slot>=ARRAY_SIZE(members)||r.input>=ARRAY_SIZE(inputs)||r.direct>1||!r.repetitions||r.repetitions>32)return -EINVAL;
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
 unsigned i;for(i=0;i<ARRAY_SIZE(inputs);i++)queries[i]=1000+(u64)inputs[i].key;
#define MEMBER(slot,id,name,ret,args,values,result,bits) {void *p=(void*)kallsyms_lookup_name(name);if(!p)return -ENOENT;members[slot].native=p;original_##id(p);patch_##id(p);}
#include "members.h"
#undef MEMBER
 return misc_register(&device);
}
device_initcall(start);
MODULE_LICENSE("GPL");
