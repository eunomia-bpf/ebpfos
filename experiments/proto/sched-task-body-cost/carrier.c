// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic direct calls on the current task; no source object is fabricated. */
#include <linux/init.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/static_call.h>
#include <linux/rcupdate.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/kallsyms.h>
#include <linux/sched.h>
#include <linux/preempt.h>
#include <asm/tsc.h>
#include "abi.h"
#include "layout.h"
#define PROG(p,name,type) (*(type *)((char *)(p)+PROG_##name))
#define AUX(p,name,type) (*(type *)((char *)PROG(p,aux,struct bpf_prog_aux *)+AUX_##name))
static noinline int empty1(struct task_struct *p){return 0;}
static noinline bool emptyb(struct task_struct *p){return false;}
static noinline int empty3(struct task_struct *p,int a,int b){return 0;}
DEFINE_STATIC_CALL(bound1,empty1);DEFINE_STATIC_CALL(native1,empty1);
DEFINE_STATIC_CALL(boundb,emptyb);DEFINE_STATIC_CALL(nativeb,emptyb);
DEFINE_STATIC_CALL(bound3,empty3);DEFINE_STATIC_CALL(native3,empty3);
static struct bpf_prog *resident;
static DEFINE_MUTEX(publisher);
static unsigned category,word_offset;
static const struct btf_type *base_type(const struct btf *btf,u32 id){unsigned n;for(n=0;n<32;n++){const struct btf_type *t=btf_type_by_id(btf,id);u32 k;if(!t)return NULL;k=BTF_INFO_KIND(t->info);if(k!=BTF_KIND_TYPEDEF&&k!=BTF_KIND_CONST&&k!=BTF_KIND_VOLATILE&&k!=BTF_KIND_RESTRICT&&k!=BTF_KIND_TYPE_TAG)return t;id=t->type;}return NULL;}
static bool contract(struct bpf_prog *p,unsigned index,unsigned kind){const struct btf *btf=AUX(p,btf,struct btf *);struct bpf_func_info *info=AUX(p,func_info,struct bpf_func_info *);const struct btf_type *f,*proto,*type;const struct btf_param *args;unsigned i,n=kind==3?3:1;
 if(!btf||!info||!index||index>=AUX(p,func_cnt,u32)||index>=AUX(p,func_info_cnt,u32))return false;
 f=btf_type_by_id(btf,info[index].type_id);if(!f||BTF_INFO_KIND(f->info)!=BTF_KIND_FUNC||BTF_INFO_VLEN(f->info)!=BTF_FUNC_GLOBAL)return false;
 proto=btf_type_by_id(btf,f->type);if(!proto||BTF_INFO_KIND(proto->info)!=BTF_KIND_FUNC_PROTO||BTF_INFO_VLEN(proto->info)!=n)return false;
 type=base_type(btf,proto->type);if(!type||BTF_INFO_KIND(type->info)!=BTF_KIND_INT||type->size!=(kind==2?1:4))return false;
 args=(const struct btf_param *)(proto+1);type=base_type(btf,args[0].type);if(!type||BTF_INFO_KIND(type->info)!=BTF_KIND_PTR)return false;type=base_type(btf,type->type);if(!type||BTF_INFO_KIND(type->info)!=BTF_KIND_STRUCT||strcmp(btf_name_by_offset(btf,type->name_off),"task_struct"))return false;
 for(i=1;i<n;i++){type=base_type(btf,args[i].type);if(!type||BTF_INFO_KIND(type->info)!=BTF_KIND_INT||type->size!=4)return false;}return true;
}
static long command(struct file *unused,unsigned cmd,unsigned long arg){
 if(cmd==TASK_BIND){struct binding r;struct bpf_prog *next=NULL,*old;void *target,*native;const char *name;unsigned kind,offset;u64 start;
  if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;
  switch(r.id){case 4709:name="task_prio";kind=1;offset=TASK_prio;break;case 4421:name="task_can_attach";kind=1;offset=TASK_attach;break;case 4358:name="sched_task_on_rq";kind=2;offset=TASK_onrq;break;case 4740:name="select_task_rq_idle";kind=3;offset=TASK_cpu;break;case 4927:name="select_task_rq_stop";kind=3;offset=TASK_cpu;break;default:return -EINVAL;}
  if(r.category!=kind||r.offset!=offset)return -EINVAL;
  native=(void *)kallsyms_lookup_name(name);if(!native)return -ENOENT;target=native;
  if(r.fd>=0){next=bpf_prog_get_type_dev(r.fd,BPF_PROG_TYPE_SYSCALL,false);if(IS_ERR(next))return PTR_ERR(next);if(!contract(next,r.index,kind)){bpf_prog_put(next);return -EINVAL;}target=(void *)PROG(AUX(next,func,struct bpf_prog **)[r.index],bpf_func,void *);if(!target){bpf_prog_put(next);return -EINVAL;}}
  mutex_lock(&publisher);old=resident;start=rdtsc_ordered();
  if(kind==1){static_call_update(bound1,target);static_call_update(native1,native);}else if(kind==2){static_call_update(boundb,target);static_call_update(nativeb,native);}else{static_call_update(bound3,target);static_call_update(native3,native);}
  r.patch_ticks=rdtsc_ordered()-start;r.tsc_khz=tsc_khz;synchronize_rcu_tasks();resident=next;category=kind;word_offset=offset;if(old)bpf_prog_put(old);mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 if(cmd==TASK_RUN){struct trial r;struct task_struct *task;unsigned i;unsigned long flags;u64 begin,sum=0;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.mode>1||!r.repetitions||r.repetitions>1024)return -EINVAL;
  mutex_lock(&publisher);task=current;preempt_disable();local_irq_save(flags);r.input_before=READ_ONCE(*(u32 *)((char *)task+word_offset));
#define MEASURE(call) do {begin=rdtsc_ordered();for(i=0;i<r.repetitions;i++)sum+=(u32)(call);r.elapsed=rdtsc_ordered()-begin;} while(0)
  if(category==1){if(r.mode)MEASURE(static_call(native1)(task));else MEASURE(static_call(bound1)(task));}
  else if(category==2){if(r.mode)MEASURE(static_call(nativeb)(task));else MEASURE(static_call(boundb)(task));}
  else if(category==3){if(r.mode)MEASURE(static_call(native3)(task,0,0));else MEASURE(static_call(bound3)(task,0,0));}
  else{local_irq_restore(flags);preempt_enable();mutex_unlock(&publisher);return -EINVAL;}
#undef MEASURE
  r.input_after=READ_ONCE(*(u32 *)((char *)task+word_offset));local_irq_restore(flags);preempt_enable();r.result=sum;mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 return -ENOTTY;
}
static const struct file_operations ops={.unlocked_ioctl=command};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-task-cost",.fops=&ops};
static int __init task_cost_init(void){return misc_register(&device);}
device_initcall(task_cost_init);
