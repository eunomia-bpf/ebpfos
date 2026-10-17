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
static struct lock_class_key class_key;
/* These are native kernel objects with the original C layouts, not BPF maps.
 * They are private diagnostic objects and never installed into the scheduler. */
static struct swait_queue_head swait_objects[32];
static struct wait_queue_head wait_objects[32];
static struct completion completion_objects[32];
static struct cfs_rq cfs_objects[32];
static struct dl_bw dl_bw_objects[32];
static struct dl_rq dl_rq_objects[32];
static unsigned char expected[32][sizeof(struct cfs_rq)+sizeof(struct dl_rq)+64];
#define swait_object swait_objects[index]
#define wait_object wait_objects[index]
#define completion_object completion_objects[index]
#define cfs_object cfs_objects[index]
#define dl_bw_object dl_bw_objects[index]
#define dl_rq_object dl_rq_objects[index]
static void *prepare(unsigned slot,unsigned input,unsigned index,size_t *size){
 void *object=NULL;*size=0;
 switch(slot){
 case 0:object=&swait_object;*size=sizeof(swait_object);break;
 case 1:object=&wait_object;*size=sizeof(wait_object);break;
 case 2:case 3:object=&completion_object;*size=sizeof(completion_object);break;
 case 4:case 7:object=&cfs_object;*size=sizeof(cfs_object);break;
 case 5:object=&dl_bw_object;*size=sizeof(dl_bw_object);break;
 case 6:object=&dl_rq_object;*size=sizeof(dl_rq_object);break;
 }
 if(object)memset(object,0,*size);
 if(slot==2||slot==3){static const u32 done[]={0,1,32,~0U};init_completion(&completion_object);completion_object.done=done[input];}
 if(slot==7){static const s64 runtime[]={0,128,-127,1048576};static const u64 weights[]={0,1,3,16};init_cfs_rq(&cfs_object);cfs_object.zero_vruntime=1000;cfs_object.sum_weight=weights[input];cfs_object.sum_w_vruntime=runtime[input];}
 return object;
}
static void state(unsigned slot,unsigned index,U64 *out){memset(out,0,8*sizeof(*out));switch(slot){
 case 0:out[0]=swait_object.task_list.next==&swait_object.task_list;out[1]=swait_object.task_list.prev==&swait_object.task_list;out[2]=raw_spin_is_locked(&swait_object.lock);break;
 case 1:out[0]=wait_object.head.next==&wait_object.head;out[1]=wait_object.head.prev==&wait_object.head;out[2]=spin_is_locked(&wait_object.lock);break;
 case 2:case 3:out[0]=completion_object.done;out[1]=completion_object.wait.task_list.next==&completion_object.wait.task_list;out[2]=completion_object.wait.task_list.prev==&completion_object.wait.task_list;out[3]=raw_spin_is_locked(&completion_object.wait.lock);break;
 case 4:out[0]=cfs_object.zero_vruntime;out[1]=cfs_object.tasks_timeline.rb_root.rb_node==NULL;out[2]=cfs_object.tasks_timeline.rb_leftmost==NULL;out[3]=raw_spin_is_locked(&cfs_object.removed.lock);break;
 case 5:out[0]=dl_bw_object.bw;out[1]=dl_bw_object.total_bw;out[2]=raw_spin_is_locked(&dl_bw_object.lock);out[3]=READ_ONCE(sysctl_sched_rt_period);out[4]=READ_ONCE(sysctl_sched_rt_runtime);break;
 case 6:out[0]=dl_rq_object.bw_ratio;out[1]=dl_rq_object.max_bw;out[2]=dl_rq_object.extra_bw;out[3]=READ_ONCE(sysctl_sched_rt_period);out[4]=READ_ONCE(sysctl_sched_rt_runtime);break;
 case 7:out[0]=cfs_object.zero_vruntime;out[1]=cfs_object.sum_weight;out[2]=cfs_object.sum_w_vruntime;out[3]=cfs_object.curr==NULL;break;
 }}
static bool same_name(const char *loaded,const char *source){static const char hex[]="0123456789abcdef",prefix[]="__wk_btf_";if(!strcmp(loaded,source))return true;if(strncmp(loaded,prefix,sizeof(prefix)-1))return false;loaded+=sizeof(prefix)-1;for(;*source;source++,loaded+=2){unsigned char c=*source;if(!loaded[0]||!loaded[1]||loaded[0]!=hex[c>>4]||loaded[1]!=hex[c&15])return false;}return !*loaded;}
static bool contract(struct bpf_prog *parent,unsigned index,const char *name){const struct btf *b=AUX(parent,btf,struct btf *);struct bpf_func_info *info=AUX(parent,func_info,struct bpf_func_info *);struct bpf_prog **functions=AUX(parent,func,struct bpf_prog **);const struct btf_type *t;if(!b||!info||!functions||!index||index>=AUX(parent,func_cnt,u32)||index>=AUX(parent,func_info_cnt,u32))return false;t=btf_type_by_id(b,info[index].type_id);return t&&BTF_INFO_KIND(t->info)==BTF_KIND_FUNC&&BTF_INFO_VLEN(t->info)==BTF_FUNC_GLOBAL&&same_name(btf_name_by_offset(b,t->name_off),name)&&functions[index]->jited;}
static long command(struct file *file,unsigned cmd,unsigned long arg){
 if(cmd==STATE_BIND){struct binding r;struct bpf_prog *next=NULL,*old;void *targets[STATE_MAX];unsigned i;U64 begin;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.count!=ARRAY_SIZE(members))return -EINVAL;
  if(r.fd>=0){next=bpf_prog_get_type_dev(r.fd,BPF_PROG_TYPE_SYSCALL,false);if(IS_ERR(next))return PTR_ERR(next);for(i=0;i<r.count;i++)if(!contract(next,r.indexes[i],members[i].name)){bpf_prog_put(next);return -EINVAL;}}
  for(i=0;i<r.count;i++)targets[i]=next?PROG(AUX(next,func,struct bpf_prog **)[r.indexes[i]],bpf_func,void *):members[i].native;
  mutex_lock(&publisher);old=resident;begin=rdtsc_ordered();for(i=0;i<r.count;i++)members[i].patch(targets[i]);r.patch_ticks=rdtsc_ordered()-begin;r.tsc_khz=tsc_khz;r.epoch=++epoch;resident=next;if(old)bpf_prog_put(old);mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 if(cmd==STATE_RUN){struct trial r;unsigned i;unsigned long flags;U64 begin,sum=0,oracle=0;size_t size;void *object;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.slot>=ARRAY_SIZE(members)||r.input>3||r.direct>1||!r.repetitions||r.repetitions>32)return -EINVAL;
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
#define MEMBER(slot,id,name,ret,args,values,result,bits) {void *p=(void*)kallsyms_lookup_name(name);if(!p)return -ENOENT;members[slot].native=p;original_##id(p);patch_##id(p);}
#include "members.h"
#undef MEMBER
 return misc_register(&device);
}
device_initcall(start);
MODULE_LICENSE("GPL");
