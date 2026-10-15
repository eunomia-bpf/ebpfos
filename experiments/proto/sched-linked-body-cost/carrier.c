// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic callers only. RT owns publication at actual Linux entries. */
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/static_call.h>
#include <linux/rcupdate.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/preempt.h>
#include <linux/kallsyms.h>
#include <asm/tsc.h>
#include "abi.h"
#include "layout.h"
#define PROG(p,n,t) (*(t *)((char *)(p)+PROG_##n))
#define AUX(p,n,t) (*(t *)((char *)PROG(p,aux,struct bpf_prog_aux *)+AUX_##n))
#define MEMBER(slot,id,name,ret,args,values,has_result,bits,address) \
 static noinline ret empty_##id args {return (ret)0;} \
 DEFINE_STATIC_CALL(bound_##id,empty_##id); \
 DEFINE_STATIC_CALL(native_##id,empty_##id); \
 static void patch_##id(void *next){static_call_update(bound_##id,next);} \
 static void original_##id(void *target){static_call_update(native_##id,target);}
#include "members.h"
#undef MEMBER
static struct {const char *name;void (*patch)(void *);void *native;} members[]={
#define MEMBER(slot,id,name,ret,args,values,has_result,bits,address) {name,patch_##id,NULL},
#include "members.h"
#undef MEMBER
};
static struct bpf_prog *resident;
static DEFINE_MUTEX(publisher);
static U64 epoch;
static const char *component_name(const struct btf *b,u32 offset){
 return btf_name_by_offset(b,offset);
}
static bool same_name(const char *loaded,const char *source){
 static const char hex[]="0123456789abcdef",prefix[]="__wk_btf_";
 if(!strcmp(loaded,source))return true;
 if(strncmp(loaded,prefix,sizeof(prefix)-1))return false;
 loaded+=sizeof(prefix)-1;
 for(;*source;source++,loaded+=2){unsigned char c=*source;if(!loaded[0]||!loaded[1]||loaded[0]!=hex[c>>4]||loaded[1]!=hex[c&15])return false;}
 return !*loaded;
}
static bool contract(struct bpf_prog *parent,unsigned index,const char *name){
 const struct btf *b=AUX(parent,btf,struct btf *);struct bpf_func_info *info=AUX(parent,func_info,struct bpf_func_info *);
 struct bpf_prog **functions=AUX(parent,func,struct bpf_prog **);const struct btf_type *type;
 if(!b||!info||!functions||!index||index>=AUX(parent,func_cnt,u32)||index>=AUX(parent,func_info_cnt,u32))return false;
 type=btf_type_by_id(b,info[index].type_id);
 return type&&BTF_INFO_KIND(type->info)==BTF_KIND_FUNC&&BTF_INFO_VLEN(type->info)==BTF_FUNC_GLOBAL&&same_name(component_name(b,type->name_off),name)&&functions[index]->jited;
}
static long command(struct file *file,unsigned cmd,unsigned long arg){
 if(cmd==LINKED_BIND){
  struct binding r;struct bpf_prog *next=NULL,*old;void *targets[LINKED_MAX];unsigned i;U64 begin;
  if(copy_from_user(&r,(void __user *)arg,sizeof(r)))return -EFAULT;
  if(r.count!=ARRAY_SIZE(members))return -EINVAL;
  if(r.fd>=0){next=bpf_prog_get_type_dev(r.fd,BPF_PROG_TYPE_SYSCALL,false);if(IS_ERR(next))return PTR_ERR(next);
   for(i=0;i<r.count;i++)if(!contract(next,r.indexes[i],members[i].name)){bpf_prog_put(next);return -EINVAL;}}
  for(i=0;i<r.count;i++)targets[i]=next?PROG(AUX(next,func,struct bpf_prog **)[r.indexes[i]],bpf_func,void *):members[i].native;
  /* The only callers enter LINKED_RUN under this mutex. They finish their
   * complete batch before a publisher can acquire it. No call-path counter. */
  mutex_lock(&publisher);old=resident;begin=rdtsc_ordered();
  for(i=0;i<r.count;i++)members[i].patch(targets[i]);
  r.patch_ticks=rdtsc_ordered()-begin;r.tsc_khz=tsc_khz;r.epoch=++epoch;
  resident=next;if(old)bpf_prog_put(old);mutex_unlock(&publisher);
  return copy_to_user((void __user *)arg,&r,sizeof(r))?-EFAULT:0;
 }
 if(cmd==LINKED_RUN){
  struct trial r;unsigned i;unsigned long flags;U64 begin,sum=0;
  if(copy_from_user(&r,(void __user *)arg,sizeof(r)))return -EFAULT;
  if(r.slot>=ARRAY_SIZE(members)||r.direct>1||!r.repetitions||r.repetitions>128)return -EINVAL;
  mutex_lock(&publisher);preempt_disable();local_irq_save(flags);
  switch(r.slot){
#define OBSERVE_0(expression) do{expression;}while(0)
#define OBSERVE_1(expression) do{sum+=(U64)(expression);}while(0)
#define MEMBER(slot,id,name,ret,args,values,has_result,bits,address) \
   case slot:begin=rdtsc_ordered(); \
    if(r.direct)for(i=0;i<r.repetitions;i++){OBSERVE_##has_result(static_call(native_##id) values);} \
    else for(i=0;i<r.repetitions;i++){OBSERVE_##has_result(static_call(bound_##id) values);} \
    r.ticks=rdtsc_ordered()-begin;break;
#include "members.h"
#undef MEMBER
#undef OBSERVE_0
#undef OBSERVE_1
  }
  local_irq_restore(flags);preempt_enable();mutex_unlock(&publisher);r.result=sum;
  return copy_to_user((void __user *)arg,&r,sizeof(r))?-EFAULT:0;
 }
 return -ENOTTY;
}
static const struct file_operations ops={.owner=THIS_MODULE,.unlocked_ioctl=command};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-linked-cost",.fops=&ops};
static int __init start(void){
#define MEMBER(slot,id,name,ret,args,values,has_result,bits,address) {void *target=(void *)kallsyms_lookup_name(name);if(!target)return -ENOENT;members[slot].native=target;original_##id(target);patch_##id(target);}
#include "members.h"
#undef MEMBER
 return misc_register(&device);
}
static void __exit finish(void){unsigned i;misc_deregister(&device);mutex_lock(&publisher);for(i=0;i<ARRAY_SIZE(members);i++)members[i].patch(members[i].native);if(resident)bpf_prog_put(resident);resident=NULL;mutex_unlock(&publisher);}
#ifdef MODULE
module_init(start);module_exit(finish);
#else
device_initcall(start);
#endif
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX2 timing callers for RT's complete linked scheduler object");
