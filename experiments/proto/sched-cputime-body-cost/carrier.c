// SPDX-License-Identifier: GPL-2.0-only
/* Timing fixture only. Real current-task storage; original native body is the oracle. */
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
#define PROG(p,n,t) (*(t *)((char *)(p)+PROG_##n))
#define AUX(p,n,t) (*(t *)((char *)PROG(p,aux,struct bpf_prog_aux *)+AUX_##n))
static noinline void empty(void *i,void *p,u64 *u,u64 *s){*u=0;*s=0;}
DEFINE_STATIC_CALL(bound,empty);DEFINE_STATIC_CALL(native,empty);
static struct bpf_prog *resident;
static DEFINE_MUTEX(publisher);
static unsigned long (*lock_fn)(void *);
static void (*unlock_fn)(void *,unsigned long);
static const struct btf_type *base_type(const struct btf *b,u32 id){unsigned i;for(i=0;i<32;i++){const struct btf_type *t=btf_type_by_id(b,id);u32 k;if(!t)return NULL;k=BTF_INFO_KIND(t->info);if(k!=BTF_KIND_TYPEDEF&&k!=BTF_KIND_CONST&&k!=BTF_KIND_VOLATILE&&k!=BTF_KIND_RESTRICT&&k!=BTF_KIND_TYPE_TAG)return t;id=t->type;}return NULL;}
static bool contract(struct bpf_prog *p,unsigned index){const struct btf *b=AUX(p,btf,struct btf *);struct bpf_func_info *info=AUX(p,func_info,struct bpf_func_info *);const struct btf_type *f,*proto,*t;const struct btf_param *args;unsigned i;
 if(!b||!info||!index||index>=AUX(p,func_cnt,u32)||index>=AUX(p,func_info_cnt,u32))return false;f=btf_type_by_id(b,info[index].type_id);if(!f||BTF_INFO_KIND(f->info)!=BTF_KIND_FUNC||BTF_INFO_VLEN(f->info)!=BTF_FUNC_GLOBAL)return false;proto=btf_type_by_id(b,f->type);if(!proto||BTF_INFO_KIND(proto->info)!=BTF_KIND_FUNC_PROTO||BTF_INFO_VLEN(proto->info)!=4||proto->type)return false;args=(const struct btf_param *)(proto+1);for(i=0;i<4;i++){t=base_type(b,args[i].type);if(!t||BTF_INFO_KIND(t->info)!=BTF_KIND_PTR)return false;}t=base_type(b,base_type(b,args[1].type)->type);return t&&BTF_INFO_KIND(t->info)==BTF_KIND_STRUCT&&!strcmp(btf_name_by_offset(b,t->name_off),"prev_cputime");}
static long command(struct file *unused,unsigned cmd,unsigned long arg){
 if(cmd==COST_BIND){struct binding r;struct bpf_prog *next=NULL,*old;void *target,*original;u64 begin;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;original=(void *)kallsyms_lookup_name("cputime_adjust");if(!original)return -ENOENT;target=original;if(r.fd>=0){next=bpf_prog_get_type_dev(r.fd,BPF_PROG_TYPE_SYSCALL,false);if(IS_ERR(next))return PTR_ERR(next);if(!contract(next,r.index)){bpf_prog_put(next);return -EINVAL;}target=(void *)PROG(AUX(next,func,struct bpf_prog **)[r.index],bpf_func,void *);if(!target){bpf_prog_put(next);return -EINVAL;}}
  mutex_lock(&publisher);old=resident;begin=rdtsc_ordered();static_call_update(bound,target);static_call_update(native,original);r.patch_ticks=rdtsc_ordered()-begin;r.tsc_khz=tsc_khz;synchronize_rcu_tasks();resident=next;if(old)bpf_prog_put(old);mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;}
 if(cmd==COST_RUN){struct trial r;void *prev,*lock;u64 *pu,*ps,old_u,old_s,input[3],u=0,s=0,begin;unsigned i;unsigned long flags,inner;
  if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.mode>1||!r.repetitions||r.repetitions>128)return -EINVAL;input[0]=r.u;input[1]=r.s;input[2]=r.rtime;r.ticks=r.sum_u=r.sum_s=0;
  mutex_lock(&publisher);preempt_disable();local_irq_save(flags);prev=(char *)current+TASK_prev;pu=(u64 *)((char *)prev+PREV_utime);ps=(u64 *)((char *)prev+PREV_stime);lock=(char *)prev+PREV_lock;
  inner=lock_fn(lock);old_u=*pu;old_s=*ps;unlock_fn(lock,inner);
  for(i=0;i<r.repetitions;i++){
   inner=lock_fn(lock);*pu=r.previous_u;*ps=r.previous_s;unlock_fn(lock,inner);u=s=0;
   if(r.mode){begin=rdtsc_ordered();static_call(native)(input,prev,&u,&s);r.ticks+=rdtsc_ordered()-begin;}
   else{begin=rdtsc_ordered();static_call(bound)(input,prev,&u,&s);r.ticks+=rdtsc_ordered()-begin;}
   r.sum_u+=u;r.sum_s+=s;inner=lock_fn(lock);r.last_u=*pu;r.last_s=*ps;unlock_fn(lock,inner);
  }
  inner=lock_fn(lock);*pu=old_u;*ps=old_s;unlock_fn(lock,inner);local_irq_restore(flags);preempt_enable();mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;}
 return -ENOTTY;
}
static const struct file_operations ops={.unlocked_ioctl=command};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-cputime-cost",.fops=&ops};
static int __init cost_init(void){lock_fn=(void *)kallsyms_lookup_name("_raw_spin_lock_irqsave");unlock_fn=(void *)kallsyms_lookup_name("_raw_spin_unlock_irqrestore");if(!lock_fn||!unlock_fn)return -ENOENT;return misc_register(&device);}
device_initcall(cost_init);
