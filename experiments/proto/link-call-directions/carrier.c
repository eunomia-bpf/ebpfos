// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic carrier. No custom code generation or verifier changes.
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/static_call.h>
#include <linux/rcupdate.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/ktime.h>
#include "abi.h"
#include "layout.h"
#define AUX_FIELD(p,name,type) (*(type *)((char *)((p)->aux)+AUX_##name))
__bpf_kfunc_start_defs();
__bpf_kfunc unsigned link_native_a(U64 a,U64 b){asm volatile("":::"memory");return ((a+b)&65535U)|(1U<<16);}
__bpf_kfunc unsigned link_native_b(U64 a,U64 b){asm volatile("":::"memory");return ((a+b)&65535U)|(2U<<16);}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(native_ids)
BTF_ID_FLAGS(func,link_native_a)
BTF_ID_FLAGS(func,link_native_b)
BTF_KFUNCS_END(native_ids)
static const struct btf_kfunc_id_set native_set={.owner=THIS_MODULE,.set=&native_ids};
static noinline unsigned native_leaf(U64 a,U64 b){asm volatile("":::"memory");return ((a+b)&65535U)|(1U<<16);}
static noinline unsigned native_import(U64 a,U64 b){return link_native_a(a,b)^64;}
DEFINE_STATIC_CALL(bound_scalar,native_leaf);
DEFINE_STATIC_CALL(fixed_scalar,native_leaf);
static struct bpf_prog *bound;
static DEFINE_MUTEX(publisher);
// The carrier calls only independently verified global functions with exactly
// this scalar ABI. Static helpers may rely on caller facts and are refused.
static const struct btf_type *base_type(const struct btf *btf,u32 id){unsigned depth;for(depth=0;depth<32;depth++){const struct btf_type *t=btf_type_by_id(btf,id);u32 kind;if(!t)return NULL;kind=BTF_INFO_KIND(t->info);if(kind!=BTF_KIND_TYPEDEF&&kind!=BTF_KIND_CONST&&kind!=BTF_KIND_VOLATILE&&kind!=BTF_KIND_RESTRICT&&kind!=BTF_KIND_TYPE_TAG)return t;id=t->type;}return NULL;}
static bool uint_type(const struct btf *btf,u32 id,unsigned size){const struct btf_type *t=base_type(btf,id);const u32 *data;if(!t||BTF_INFO_KIND(t->info)!=BTF_KIND_INT||t->size!=size)return false;data=(const u32 *)(t+1);return !(BTF_INT_ENCODING(*data)&BTF_INT_SIGNED)&&BTF_INT_BITS(*data)==size*8;}
static bool scalar_contract(struct bpf_prog *p,unsigned index){const struct btf *btf=AUX_FIELD(p,btf,struct btf *);const struct btf_type *f,*proto;const struct btf_param *args;struct bpf_func_info *info=AUX_FIELD(p,func_info,struct bpf_func_info *);struct bpf_prog **functions=AUX_FIELD(p,func,struct bpf_prog **);
 if(!btf||!index||index>=AUX_FIELD(p,func_cnt,u32)||index>=AUX_FIELD(p,func_info_cnt,u32)||!functions||!info)return false;
 f=btf_type_by_id(btf,info[index].type_id);
 if(!f||BTF_INFO_KIND(f->info)!=BTF_KIND_FUNC||BTF_INFO_VLEN(f->info)!=BTF_FUNC_GLOBAL)return false;
 proto=btf_type_by_id(btf,f->type);if(!proto||BTF_INFO_KIND(proto->info)!=BTF_KIND_FUNC_PROTO||BTF_INFO_VLEN(proto->info)!=2||!uint_type(btf,proto->type,4))return false;
 args=(const struct btf_param *)(proto+1);return uint_type(btf,args[0].type,8)&&uint_type(btf,args[1].type,8)&&functions[index]->jited;
}
static long command(struct file *unused,unsigned cmd,unsigned long arg){
 if(cmd==LINK_BIND){struct binding r;struct bpf_prog *next=NULL,*old;typeof(&native_leaf) target=native_leaf;u64 before,patched;
  if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;
  if(r.fd>=0){next=bpf_prog_get_type_dev(r.fd,BPF_PROG_TYPE_RAW_TRACEPOINT,false);if(IS_ERR(next))return PTR_ERR(next);if(next->sleepable||!scalar_contract(next,r.index)){bpf_prog_put(next);return -EINVAL;}target=(void *)AUX_FIELD(next,func,struct bpf_prog **)[r.index]->bpf_func;}
  mutex_lock(&publisher);old=bound;before=ktime_get_ns();
  static_call_update(fixed_scalar,target);static_call_update(bound_scalar,target);patched=ktime_get_ns();synchronize_rcu_tasks();r.patch_ns=patched-before;r.grace_ns=ktime_get_ns()-patched;bound=next;if(old)bpf_prog_put(old);mutex_unlock(&publisher);
  return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 if(cmd==LINK_RUN){struct trial r;u64 before,sum=0;unsigned i;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.mode>3||!r.repetitions||r.repetitions>4096)return -EINVAL;
  mutex_lock(&publisher);before=ktime_get_ns();
  if(r.mode==0)for(i=0;i<r.repetitions;i++)sum+=static_call(fixed_scalar)(r.seed,7);
  else if(r.mode==1)for(i=0;i<r.repetitions;i++)sum+=static_call(bound_scalar)(r.seed,7);
  else if(r.mode==2)for(i=0;i<r.repetitions;i++)sum+=native_leaf(r.seed,7);
  else for(i=0;i<r.repetitions;i++)sum+=native_import(r.seed,7);
  r.elapsed=ktime_get_ns()-before;r.result=sum;mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;
 }
 return -ENOTTY;
}
static const struct file_operations ops={.owner=THIS_MODULE,.unlocked_ioctl=command};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-link-directions",.fops=&ops};
static int __init start(void){int err=register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT,&native_set);return err?err:misc_register(&device);}
static void __exit finish(void){misc_deregister(&device);static_call_update(fixed_scalar,native_leaf);static_call_update(bound_scalar,native_leaf);synchronize_rcu_tasks();if(bound)bpf_prog_put(bound);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");MODULE_DESCRIPTION("Prototype: typed global JIT calls and resolved native imports");
