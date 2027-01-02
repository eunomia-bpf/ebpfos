// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#include <linux/delay.h>
#include "epoch_snapshot.h"
unsigned char v_users_values[64] __aligned(8);
static unsigned int layout,applies,undoes,native_conversions;
static int hold,ready,fail_after;
module_param(layout,uint,0400);module_param(applies,uint,0400);module_param(undoes,uint,0400);
module_param(native_conversions,uint,0400);module_param(hold,int,0600);module_param(ready,int,0400);module_param(fail_after,int,0600);
void v_users_pause(void)
{if(READ_ONCE(hold)){WRITE_ONCE(ready,1);while(READ_ONCE(hold))msleep(10);WRITE_ONCE(ready,0);}}
extern unsigned long rt_users_read(unsigned long),rt_users_add(unsigned long),rt_users_offset(unsigned long);
__attribute__((__noinline__,patchable_function_entry(5,0))) notrace unsigned long rt_users_unrelated(unsigned long value){return value;}
static const void *const entries[]={rt_users_read,rt_users_add,rt_users_offset,rt_users_unrelated};
const void *const *const ebpfos_native_entry_functions=entries;
const u32 ebpfos_native_entry_function_count=ARRAY_SIZE(entries);
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[]={4,4,4,4};
#else
static const u8 offsets[]={0,0,0,0};
#endif
const u8 *const ebpfos_native_entry_offsets=offsets;
NOKPROBE_SYMBOL(rt_users_read);NOKPROBE_SYMBOL(rt_users_add);NOKPROBE_SYMBOL(rt_users_offset);NOKPROBE_SYMBOL(rt_users_unrelated);
struct frame {struct rt_epoch_population_header header;unsigned char data[64];};
static void *targets[4];static unsigned char backup[64];
static struct rt_epoch_snapshot snapshot={.targets=targets,.backup=backup,.capacity=4,.record_bytes=16};
static struct frame source,target;static unsigned int saved_layout;
static int prepare(void *buffer,unsigned int bytes)
{
 int error=rt_epoch_snapshot_begin(&snapshot,buffer,bytes);if(error)return error;
 saved_layout=layout;++applies;
 for(unsigned int i=0;i<4;++i){error=rt_epoch_snapshot_add(&snapshot,buffer,v_users_values+i*16);if(error)return error;}
 rt_epoch_snapshot_finish(&snapshot,buffer);return 0;
}
static int commit(const void *buffer,unsigned int bytes,unsigned int reverse)
{
 const struct frame *frame=buffer;int error;
 if(reverse>1||bytes!=sizeof(*frame)||!snapshot.ready||frame->header.count!=4)return -EINVAL;
 if(READ_ONCE(fail_after))for(unsigned int i=0;i<4;++i){
  rt_epoch_snapshot_copy(&snapshot,snapshot.targets[i],frame->data+i*16);
  if(READ_ONCE(fail_after)==i+1)return -ECANCELED;
 }
 error=rt_epoch_snapshot_commit(&snapshot,buffer,bytes);if(!error)layout=reverse?0:1;return error;
}
static int restore(void)
{if(snapshot.ready){rt_epoch_snapshot_restore(&snapshot);layout=saved_layout;++undoes;}return 0;}
extern int gm_migrate_generated(const void *,size_t,void *,size_t);
extern int gm_migrate_reverse_generated(const void *,size_t,void *,size_t);
static int convert(unsigned int action,bool reverse)
{
 int error;if(action==RT_EPOCH_UNDO)return restore();if(action!=RT_EPOCH_APPLY)return -EINVAL;
 error=prepare(&source,sizeof(source));if(error)return error;target.header=source.header;
 for(unsigned int i=0;i<4;++i){++native_conversions;
  error=reverse?gm_migrate_reverse_generated(source.data+i*16,16,target.data+i*16,16):gm_migrate_generated(source.data+i*16,16,target.data+i*16,16);
  if(error)return error;
 }
 return commit(&target,sizeof(target),reverse);
}
__attribute__((__noinline__)) int v_users_forward(unsigned int action){return convert(action,false);}
__attribute__((__noinline__)) int v_users_reverse(unsigned int action){return convert(action,true);}
__bpf_kfunc_start_defs();
__bpf_kfunc int bpf_v_users_prepare(void *buffer,unsigned int buffer__sz){return prepare(buffer,buffer__sz);}
__bpf_kfunc int bpf_v_users_commit(const void *buffer,unsigned int buffer__sz,unsigned int reverse){return commit(buffer,buffer__sz,reverse);}
__bpf_kfunc int bpf_v_users_restore(void){return restore();}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(users_kfunc_ids)
BTF_ID_FLAGS(func,bpf_v_users_prepare)
BTF_ID_FLAGS(func,bpf_v_users_commit)
BTF_ID_FLAGS(func,bpf_v_users_restore)
BTF_KFUNCS_END(users_kfunc_ids)
static const struct btf_kfunc_id_set users_kfunc_set={.owner=THIS_MODULE,.set=&users_kfunc_ids};
static ssize_t values_read(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{return simple_read_from_buffer(buffer,bytes,offset,v_users_values,sizeof(v_users_values));}
static ssize_t state_read(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{char text[64];int count=scnprintf(text,sizeof(text),"%lu %lu\n",rt_users_read(0),rt_users_offset(0));return simple_read_from_buffer(buffer,bytes,offset,text,count);}
static const struct proc_ops values_ops={.proc_read=values_read},state_ops={.proc_read=state_read};
static int add_set(const char *text,const struct kernel_param *unused)
{unsigned long value;int error=kstrtoul(text,10,&value);if(error)return error;rt_users_add(value);return 0;}
static const struct kernel_param_ops add_ops={.set=add_set};module_param_cb(add,&add_ops,NULL,0200);
static int __init start(void)
{
 int error=register_btf_kfunc_id_set(BPF_PROG_TYPE_TRACING,&users_kfunc_set);if(error)return error;
 for(unsigned int i=0;i<4;++i){u32 values[]={3,7};memcpy(v_users_values+i*16,values,8);}
 if(!proc_create("users_values",0400,NULL,&values_ops))return -ENOMEM;
 if(!proc_create("users_state",0400,NULL,&state_ops)){remove_proc_entry("users_values",NULL);return -ENOMEM;}
 return 0;
}
static void __exit finish(void){remove_proc_entry("users_values",NULL);remove_proc_entry("users_state",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
