// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic carrier; scalar code only, no scheduler object is fabricated.
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/static_call.h>
#include <linux/rcupdate.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/ktime.h>
#include "abi.h"
#include "layout.h"
#include "registry.h"
#define AUX(p,name,type) (*(type *)((char *)(p)->aux+AUX_##name))
static noinline U64 absent(U64 a,U64 b,U64 c,U64 d){return 0;}
DEFINE_STATIC_CALL(bound_body,absent);
DEFINE_STATIC_CALL(fixed_body,absent);
DEFINE_STATIC_CALL(native_body,absent);
static struct bpf_prog *bound;
static DEFINE_MUTEX(publisher);
static const struct btf_type *base_type(const struct btf *btf,u32 id){unsigned n;for(n=0;n<32;n++){const struct btf_type *t=btf_type_by_id(btf,id);u32 k;if(!t)return NULL;k=BTF_INFO_KIND(t->info);if(k!=BTF_KIND_TYPEDEF&&k!=BTF_KIND_CONST&&k!=BTF_KIND_VOLATILE&&k!=BTF_KIND_RESTRICT&&k!=BTF_KIND_TYPE_TAG)return t;id=t->type;}return NULL;}
static bool scalar64(const struct btf *btf,u32 id){const struct btf_type *t=base_type(btf,id);const u32 *data;if(!t||BTF_INFO_KIND(t->info)!=BTF_KIND_INT||t->size!=8)return false;data=(const u32 *)(t+1);return !(BTF_INT_ENCODING(*data)&BTF_INT_SIGNED)&&BTF_INT_BITS(*data)==64;}
static bool contract(struct bpf_prog *p,unsigned index){const struct btf *btf=AUX(p,btf,struct btf *);struct bpf_func_info *info=AUX(p,func_info,struct bpf_func_info *);struct bpf_prog **functions=AUX(p,func,struct bpf_prog **);const struct btf_type *f,*proto;const struct btf_param *args;unsigned i;
 if(!btf||!info||!functions||!index||index>=AUX(p,func_cnt,u32)||index>=AUX(p,func_info_cnt,u32))return false;
 f=btf_type_by_id(btf,info[index].type_id);if(!f||BTF_INFO_KIND(f->info)!=BTF_KIND_FUNC||BTF_INFO_VLEN(f->info)!=BTF_FUNC_GLOBAL)return false;
 proto=btf_type_by_id(btf,f->type);if(!proto||BTF_INFO_KIND(proto->info)!=BTF_KIND_FUNC_PROTO||BTF_INFO_VLEN(proto->info)!=4||!scalar64(btf,proto->type))return false;
 args=(const struct btf_param *)(proto+1);for(i=0;i<4;i++)if(!scalar64(btf,args[i].type))return false;return functions[index]->jited;
}
static long command(struct file *unused,unsigned cmd,unsigned long arg){
 if(cmd==SCHED_BIND||cmd==SCHED_PAIR_BIND){struct binding r;struct paired_binding pair={};bool paired=cmd==SCHED_PAIR_BIND;struct bpf_prog *next=NULL,*old;typeof(&absent) native=NULL,target,other;unsigned i;u64 begin,patched;
  if(paired){if(copy_from_user(&pair,(void __user*)arg,sizeof(pair)))return -EFAULT;r=(struct binding){.fd=pair.fd,.index=pair.first,.id=pair.id};}else if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;
  for(i=0;i<ARRAY_SIZE(native_table);i++){if(native_table[i].id==r.id)native=native_table[i].call;}
  if(!native)return -ENOENT;
  target=native;other=native;if(r.fd>=0){next=bpf_prog_get_type_dev(r.fd,BPF_PROG_TYPE_RAW_TRACEPOINT,false);if(IS_ERR(next))return PTR_ERR(next);if(next->sleepable||!contract(next,r.index)||(paired&&!contract(next,pair.second))){bpf_prog_put(next);return -EINVAL;}target=(void *)AUX(next,func,struct bpf_prog **)[r.index]->bpf_func;other=paired?(void *)AUX(next,func,struct bpf_prog **)[pair.second]->bpf_func:target;}
  mutex_lock(&publisher);old=bound;begin=ktime_get_ns();static_call_update(native_body,native);static_call_update(fixed_body,target);static_call_update(bound_body,other);patched=ktime_get_ns();synchronize_rcu_tasks();r.patch_ns=patched-begin;r.grace_ns=ktime_get_ns()-patched;bound=next;if(old)bpf_prog_put(old);mutex_unlock(&publisher);
  if(paired){pair.patch_ns=r.patch_ns;pair.grace_ns=r.grace_ns;return copy_to_user((void __user*)arg,&pair,sizeof(pair))?-EFAULT:0;}return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 if(cmd==SCHED_RUN){struct trial r;unsigned i;U64 sum=0,begin;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.mode>2||!r.repetitions||r.repetitions>4096)return -EINVAL;mutex_lock(&publisher);begin=ktime_get_ns();
  if(r.mode==0)for(i=0;i<r.repetitions;i++)sum+=static_call(fixed_body)(r.args[0],r.args[1],r.args[2],r.args[3]);
  else if(r.mode==1)for(i=0;i<r.repetitions;i++)sum+=static_call(bound_body)(r.args[0],r.args[1],r.args[2],r.args[3]);
  else for(i=0;i<r.repetitions;i++)sum+=static_call(native_body)(r.args[0],r.args[1],r.args[2],r.args[3]);
  r.elapsed=ktime_get_ns()-begin;r.result=sum;mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 return -ENOTTY;
}
static const struct file_operations ops={.owner=THIS_MODULE,.unlocked_ioctl=command};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-sched-body",.fops=&ops};
static int __init start(void){return misc_register(&device);}
static void __exit finish(void){misc_deregister(&device);static_call_update(bound_body,absent);static_call_update(fixed_body,absent);static_call_update(native_body,absent);synchronize_rcu_tasks();if(bound)bpf_prog_put(bound);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
