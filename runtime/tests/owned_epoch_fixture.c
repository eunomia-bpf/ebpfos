// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Closed scalar population diagnostic; no Linux-source admission claim. */
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/delay.h>
#include <linux/atomic.h>
#include <linux/bpf.h>
#include <linux/proc_fs.h>
#include <linux/uaccess.h>
#ifdef V_EPOCH_BPF_KFUNCS
#include <linux/btf.h>
#include <linux/btf_ids.h>
#endif
#define BODY __attribute__((__noinline__,optnone)) __visible
#define ENTRY BODY __attribute__((patchable_function_entry(5,0))) notrace
/* The caller-site variant exercises the same generated epoch with an
 * unpadded noinstr add entry. The sum entry keeps its ordinary reservation. */
#ifdef V_EPOCH_NOTRACE
#define V_EPOCH_CALL_SITES
#define ADD_ENTRY notrace BODY
#define ADD_BODY notrace BODY
#define SUM_BODY notrace
#elif defined(V_EPOCH_CALL_SITES)
#define ADD_ENTRY noinstr BODY
#define ADD_BODY noinstr BODY
#define SUM_BODY noinstr
#else
#define ADD_ENTRY ENTRY
#define ADD_BODY BODY
#define SUM_BODY
#endif
#define COUNT 256
#include "owned_epoch_types.h"
static struct v_epoch_old objects[COUNT];
static unsigned char before[sizeof(objects)], next[sizeof(objects)];
static unsigned int layout, saved_layout;
static int hold, fail_after, ready;
static unsigned int applies, undoes, native_conversions;
module_param(hold,int,0600);module_param(fail_after,int,0600);
module_param(ready,int,0400);module_param(layout,uint,0400);
module_param(applies,uint,0400);module_param(undoes,uint,0400);
module_param(native_conversions,uint,0400);
extern int gm_migrate_generated(const void *,size_t,void *,size_t);
extern int gm_migrate_reverse_generated(const void *,size_t,void *,size_t);
static SUM_BODY unsigned long old_sum(void)
{
 unsigned long sum=0;unsigned int i;
 for(i=0;i<COUNT;++i)sum+=(unsigned long)objects[i].a+objects[i].b;
 return sum;
}
static SUM_BODY unsigned long new_sum(void)
{
 struct v_epoch_new *values=(void *)objects;unsigned long sum=0;unsigned int i;
 for(i=0;i<COUNT;++i)sum+=values[i].a+values[i].b;
 return sum;
}
ENTRY unsigned long v_epoch_sum(unsigned long unused) { return old_sum(); }
ADD_ENTRY unsigned long v_epoch_add(unsigned long value)
{ unsigned int i;for(i=0;i<COUNT;++i)objects[i].a+=value;return old_sum(); }
BODY unsigned long v_epoch_sum_v1(unsigned long unused)
{
 if(READ_ONCE(hold)){WRITE_ONCE(ready,1);while(READ_ONCE(hold))msleep(10);WRITE_ONCE(ready,0);}
 return old_sum();
}
ADD_BODY unsigned long v_epoch_add_v1(unsigned long value)
{ unsigned int i;for(i=0;i<COUNT;++i)objects[i].a+=value;return old_sum(); }
BODY unsigned long v_epoch_sum_v2(unsigned long unused) { return new_sum(); }
ADD_BODY unsigned long v_epoch_add_v2(unsigned long value)
{ struct v_epoch_new *values=(void *)objects;unsigned int i;for(i=0;i<COUNT;++i)values[i].a+=value;return new_sum(); }
static int conversion(unsigned int action,bool reverse)
{
 unsigned int i;int error;
 if(action==BPF_ENTRY_EPOCH_UNDO){memcpy(objects,before,sizeof(objects));layout=saved_layout;++undoes;return 0;}
 if(action!=BPF_ENTRY_EPOCH_APPLY)return -EINVAL;
 memcpy(before,objects,sizeof(objects));saved_layout=layout;++applies;
 for(i=0;i<COUNT;++i){
  ++native_conversions;
  void *from=(void *)objects+i*sizeof(objects[0]),*to=next+i*sizeof(objects[0]);
  error=reverse?gm_migrate_reverse_generated(from,sizeof(objects[0]),to,sizeof(objects[0])):
   gm_migrate_generated(from,sizeof(objects[0]),to,sizeof(objects[0]));
  if(error)return error;
 }
 if(READ_ONCE(fail_after)){
  memcpy(objects,next,sizeof(objects[0]));return -ECANCELED;
 }
 memcpy(objects,next,sizeof(objects));layout=reverse?0:1;return 0;
}
BODY int v_epoch_forward(unsigned int action) { return conversion(action,false); }
BODY int v_epoch_reverse(unsigned int action) { return conversion(action,true); }
#ifdef V_EPOCH_BPF_KFUNCS
/* Test-only native conversion boundary. The callback itself is verified eBPF;
 * these staged conversion bodies still use the BTF-generated native emitter. */
__bpf_kfunc_start_defs();
__bpf_kfunc int bpf_v_epoch_forward(unsigned int action) { return conversion(action,false); }
__bpf_kfunc int bpf_v_epoch_reverse(unsigned int action) { return conversion(action,true); }
#ifdef V_EPOCH_BPF_CONVERSION
/* Only population snapshot/publication remains native in this diagnostic.
 * These helpers perform no field conversion and run only during the epoch. */
static bool population_saved;
__bpf_kfunc int bpf_v_epoch_prepare(void *buffer,unsigned int buffer__sz)
{
 population_saved=false;
 if(buffer__sz!=sizeof(objects))return -EINVAL;
 memcpy(before,objects,sizeof(objects));saved_layout=layout;++applies;
 memcpy(buffer,objects,sizeof(objects));population_saved=true;return 0;
}
__bpf_kfunc int bpf_v_epoch_commit(const void *buffer,unsigned int buffer__sz,unsigned int reverse)
{
 if(!population_saved||buffer__sz!=sizeof(objects)||reverse>1)return -EINVAL;
 if(READ_ONCE(fail_after)){memcpy(objects,buffer,sizeof(objects[0]));return -ECANCELED;}
 memcpy(objects,buffer,sizeof(objects));layout=reverse?0:1;return 0;
}
__bpf_kfunc int bpf_v_epoch_restore(void)
{
 if(population_saved){memcpy(objects,before,sizeof(objects));layout=saved_layout;++undoes;population_saved=false;}
 return 0;
}
#endif
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(v_epoch_kfunc_ids)
BTF_ID_FLAGS(func,bpf_v_epoch_forward)
BTF_ID_FLAGS(func,bpf_v_epoch_reverse)
#ifdef V_EPOCH_BPF_CONVERSION
BTF_ID_FLAGS(func,bpf_v_epoch_prepare)
BTF_ID_FLAGS(func,bpf_v_epoch_commit)
BTF_ID_FLAGS(func,bpf_v_epoch_restore)
#endif
BTF_KFUNCS_END(v_epoch_kfunc_ids)
static const struct btf_kfunc_id_set v_epoch_kfunc_set={.owner=THIS_MODULE,.set=&v_epoch_kfunc_ids};
#endif
BODY int v_epoch_bad(void) { return 0; }
BODY int v_epoch_signed(int action) { return 0; }
ENTRY unsigned long v_epoch_unused(unsigned long value) { return value; }
BODY unsigned long v_epoch_unused_version(unsigned long value) { return value+99; }
#ifdef V_EPOCH_CALL_SITES
static const void *const entries[]={v_epoch_sum,v_epoch_unused};
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[]={4,4};
#else
static const u8 offsets[]={0,0};
#endif
#else
static const void *const entries[]={v_epoch_sum,v_epoch_add,v_epoch_unused};
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[]={4,4,4};
#else
static const u8 offsets[]={0,0,0};
#endif
#endif
const void *const *const ebpfos_native_entry_functions=entries;
const u8 *const ebpfos_native_entry_offsets=offsets;
const u32 ebpfos_native_entry_function_count=ARRAY_SIZE(entries);
NOKPROBE_SYMBOL(v_epoch_sum);NOKPROBE_SYMBOL(v_epoch_add);NOKPROBE_SYMBOL(v_epoch_unused);
static ssize_t observe_read(struct file *file,char __user *buffer,size_t length,loff_t *offset)
{
 char result[32];int count;
 if(*offset)return 0;
 count=scnprintf(result,sizeof(result),"%lu\n",v_epoch_sum(0));
 return simple_read_from_buffer(buffer,length,offset,result,count);
}
static int add_set(const char *buffer,const struct kernel_param *unused)
{ unsigned long value;int error=kstrtoul(buffer,10,&value);if(error)return error;v_epoch_add(value);return 0; }
static int bytes_get(char *buffer,const struct kernel_param *unused)
{
 unsigned int i;unsigned long hash=0;unsigned char *bytes=(void *)objects;
 for(i=0;i<sizeof(objects);++i)hash=hash*31+bytes[i];
 return scnprintf(buffer,PAGE_SIZE,"%lu\n",hash);
}
static int overflow_set(const char *buffer,const struct kernel_param *unused)
{ struct v_epoch_new *values=(void *)objects;values[COUNT-1].b=1ULL<<40;return 0; }
static int repair_set(const char *buffer,const struct kernel_param *unused)
{ struct v_epoch_new *values=(void *)objects;values[COUNT-1].b=7;return 0; }
static const struct kernel_param_ops add_ops={.set=add_set},bytes_ops={.get=bytes_get},overflow_ops={.set=overflow_set},repair_ops={.set=repair_set};
module_param_cb(add,&add_ops,NULL,0200);
module_param_cb(bytes,&bytes_ops,NULL,0400);module_param_cb(overflow,&overflow_ops,NULL,0200);module_param_cb(repair,&repair_ops,NULL,0200);
static ssize_t population_read(struct file *file,char __user *buffer,size_t length,loff_t *offset)
{ return simple_read_from_buffer(buffer,length,offset,objects,sizeof(objects)); }
static const struct proc_ops population_ops={.proc_read=population_read},observe_ops={.proc_read=observe_read};
static int __init start(void)
{
#ifdef V_EPOCH_BPF_KFUNCS
 int error=register_btf_kfunc_id_set(BPF_PROG_TYPE_TRACING,&v_epoch_kfunc_set);
 if(error)return error;
#endif
 unsigned int i;for(i=0;i<COUNT;++i){objects[i].a=3;objects[i].b=7;}
 if(!proc_create("owned_epoch_population",0400,NULL,&population_ops))return -ENOMEM;
 if(!proc_create("owned_epoch_observe",0400,NULL,&observe_ops)){
  remove_proc_entry("owned_epoch_population",NULL);return -ENOMEM;
 }
 return 0;
}
static void __exit finish(void)
{ remove_proc_entry("owned_epoch_observe",NULL);remove_proc_entry("owned_epoch_population",NULL); }
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
