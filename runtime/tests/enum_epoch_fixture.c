// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Diagnostic source: a closed population whose enum encoding changes. */
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include "enum_epoch_types.h"
#include "epoch_snapshot.h"
#define COUNT 6
#define BODY __attribute__((__noinline__,optnone)) __visible
#define ENTRY BODY __attribute__((patchable_function_entry(5,0))) notrace
static union {struct v_enum_old old;struct v_enum_new next;} objects[COUNT];
static unsigned int layout,saved_layout,conversions;
static int fail_after;
module_param(layout,uint,0400);module_param(conversions,uint,0400);module_param(fail_after,int,0600);
static const enum v_old_status old_values[]={V_OLD_IDLE,V_OLD_READY,V_OLD_BUSY};
static const enum v_new_status new_values[]={V_NEW_IDLE,V_NEW_READY,V_NEW_BUSY};
#ifdef RT_ENUM_UNCHANGED_HOLDER
/* An unchanged Native dependency with no record accesses. Keep the real
 * call: the opaque assembly output prevents interprocedural constant folding. */
ENTRY unsigned long v_enum_hold(unsigned long n){asm volatile("" : "+r"(n));return n;}
BODY unsigned long v_enum_hold_v1(unsigned long n){asm volatile("" : "+r"(n));return n;}
BODY unsigned long v_enum_hold_v2(unsigned long n){asm volatile("" : "+r"(n));return n;}
#endif
static unsigned long observe(bool wide)
{
 unsigned long result=0;
#ifdef RT_ENUM_UNCHANGED_HOLDER
 result=v_enum_hold(result);
#endif
 for(unsigned int i=0;i<COUNT;++i){
  if(wide){
   switch(objects[i].next.status){
    case V_NEW_IDLE:break;case V_NEW_READY:result+=1;break;case V_NEW_BUSY:result+=2;break;
    default:return ~0UL;
   }
   result+=10*objects[i].next.count;
  } else {
   switch(objects[i].old.status){
    case V_OLD_IDLE:break;case V_OLD_READY:result+=1;break;case V_OLD_BUSY:result+=2;break;
    default:return ~0UL;
   }
   result+=10*objects[i].old.count;
  }
 }
 return result;
}
static unsigned long advance(unsigned long step,bool wide)
{
#ifdef RT_ENUM_UNCHANGED_HOLDER
 step=v_enum_hold(step);
#endif
 for(unsigned int i=0;i<COUNT;++i){
  if(wide){
   objects[i].next.count+=step;
   switch(objects[i].next.status){
    case V_NEW_IDLE:objects[i].next.status=V_NEW_READY;break;
    case V_NEW_READY:objects[i].next.status=V_NEW_BUSY;break;
    case V_NEW_BUSY:objects[i].next.status=V_NEW_IDLE;break;
   }
  } else {
   objects[i].old.count+=step;
   switch(objects[i].old.status){
    case V_OLD_IDLE:objects[i].old.status=V_OLD_READY;break;
    case V_OLD_READY:objects[i].old.status=V_OLD_BUSY;break;
    case V_OLD_BUSY:objects[i].old.status=V_OLD_IDLE;break;
   }
  }
 }
 return observe(wide);
}
ENTRY unsigned long v_enum_read(unsigned long unused){return observe(false);}
ENTRY unsigned long v_enum_step(unsigned long n){return advance(n,false);}
BODY unsigned long v_enum_read_v1(unsigned long unused){return observe(false);}
BODY unsigned long v_enum_step_v1(unsigned long n){return advance(n,false);}
BODY unsigned long v_enum_read_v2(unsigned long unused){return observe(true);}
BODY unsigned long v_enum_step_v2(unsigned long n){return advance(n,true);}
static const void *const entries[]={v_enum_read,v_enum_step,
#ifdef RT_ENUM_UNCHANGED_HOLDER
 v_enum_hold,
#endif
};
const void *const *const ebpfos_native_entry_functions=entries;
const u32 ebpfos_native_entry_function_count=ARRAY_SIZE(entries);
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[]={4,4,
#ifdef RT_ENUM_UNCHANGED_HOLDER
 4,
#endif
};
#else
static const u8 offsets[]={0,0,
#ifdef RT_ENUM_UNCHANGED_HOLDER
 0,
#endif
};
#endif
const u8 *const ebpfos_native_entry_offsets=offsets;
NOKPROBE_SYMBOL(v_enum_read);NOKPROBE_SYMBOL(v_enum_step);
#ifdef RT_ENUM_UNCHANGED_HOLDER
NOKPROBE_SYMBOL(v_enum_hold);
#endif
struct frame {struct rt_epoch_population_header header;unsigned char data[COUNT*16];};
static struct frame source_frame,target_frame;
static unsigned char backup[COUNT*16];static void *targets[COUNT];
static struct rt_epoch_snapshot snapshot={.targets=targets,.backup=backup,.capacity=COUNT,.record_bytes=16};
static int prepare(void *buffer,unsigned int bytes)
{
 int error=rt_epoch_snapshot_begin(&snapshot,buffer,bytes);if(error)return error;
 saved_layout=layout;
 for(unsigned int i=0;i<COUNT;++i){error=rt_epoch_snapshot_add(&snapshot,buffer,&objects[i]);if(error)return error;}
 rt_epoch_snapshot_finish(&snapshot,buffer);return 0;
}
static int commit(const void *buffer,unsigned int bytes,unsigned int reverse)
{
 if(reverse>1||bytes!=sizeof(struct frame))return -EINVAL;
 if(fail_after){
  for(unsigned int i=0;i<COUNT;++i){
   rt_epoch_snapshot_write(&snapshot,targets[i],rt_epoch_const_records(buffer)+i*16);
   if(i+1==fail_after)return -ECANCELED;
  }
 }
 int error=rt_epoch_snapshot_commit(&snapshot,buffer,bytes);if(!error)layout=!reverse;return error;
}
static int restore(void){rt_epoch_snapshot_restore(&snapshot);layout=saved_layout;return 0;}
extern int gm_migrate_generated(const void *,size_t,void *,size_t);
extern int gm_migrate_reverse_generated(const void *,size_t,void *,size_t);
static int convert(unsigned int action,bool reverse)
{
 if(action==RT_EPOCH_UNDO)return restore();
 if(action!=RT_EPOCH_APPLY)return -EINVAL;
 int error=prepare(&source_frame,sizeof(source_frame));if(error)return error;
 target_frame.header=source_frame.header;
 for(unsigned int i=0;i<COUNT;++i){
  ++conversions;
  error=reverse?gm_migrate_reverse_generated(source_frame.data+i*16,16,target_frame.data+i*16,16):
    gm_migrate_generated(source_frame.data+i*16,16,target_frame.data+i*16,16);
  if(error)return error;
 }
 return commit(&target_frame,sizeof(target_frame),reverse);
}
BODY int v_enum_forward(unsigned int action){return convert(action,false);}
BODY int v_enum_reverse(unsigned int action){return convert(action,true);}
__bpf_kfunc_start_defs();
__bpf_kfunc int bpf_v_enum_prepare(void *buffer,unsigned int buffer__sz){return prepare(buffer,buffer__sz);}
__bpf_kfunc int bpf_v_enum_commit(const void *buffer,unsigned int buffer__sz,unsigned int reverse){return commit(buffer,buffer__sz,reverse);}
__bpf_kfunc int bpf_v_enum_restore(void){return restore();}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(enum_kfuncs)
BTF_ID_FLAGS(func,bpf_v_enum_prepare)
BTF_ID_FLAGS(func,bpf_v_enum_commit)
BTF_ID_FLAGS(func,bpf_v_enum_restore)
BTF_KFUNCS_END(enum_kfuncs)
static const struct btf_kfunc_id_set enum_set={.owner=THIS_MODULE,.set=&enum_kfuncs};
static int step_set(const char *text,const struct kernel_param *unused)
{unsigned long n;int error=kstrtoul(text,10,&n);if(error)return error;v_enum_step(n);return 0;}
static int invalid_set(const char *text,const struct kernel_param *unused)
{if(layout)objects[COUNT-1].next.status=999;else objects[COUNT-1].old.status=999;return 0;}
static int repair_set(const char *text,const struct kernel_param *unused)
{unsigned long phase;int error=kstrtoul(text,10,&phase);if(error||phase>2)return -EINVAL;
 if(layout)objects[COUNT-1].next.status=new_values[phase];else objects[COUNT-1].old.status=old_values[phase];return 0;}
static const struct kernel_param_ops step_ops={.set=step_set},invalid_ops={.set=invalid_set},repair_ops={.set=repair_set};
module_param_cb(step,&step_ops,NULL,0200);module_param_cb(invalid,&invalid_ops,NULL,0200);module_param_cb(repair,&repair_ops,NULL,0200);
static ssize_t values_read(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{return simple_read_from_buffer(buffer,bytes,offset,objects,sizeof(objects));}
static ssize_t observe_read(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{char text[32];int n=scnprintf(text,sizeof(text),"%lu\n",v_enum_read(0));return simple_read_from_buffer(buffer,bytes,offset,text,n);}
static const struct proc_ops values_ops={.proc_read=values_read},observe_ops={.proc_read=observe_read};
static int __init start(void)
{
 int error=register_btf_kfunc_id_set(BPF_PROG_TYPE_TRACING,&enum_set);if(error)return error;
 for(unsigned int i=0;i<COUNT;++i){objects[i].old.count=10+i;objects[i].old.status=old_values[i%3];}
 if(!proc_create("enum_epoch_values",0400,NULL,&values_ops))return -ENOMEM;
 if(!proc_create("enum_epoch_observe",0400,NULL,&observe_ops)){remove_proc_entry("enum_epoch_values",NULL);return -ENOMEM;}
 return 0;
}
static void __exit finish(void){remove_proc_entry("enum_epoch_values",NULL);remove_proc_entry("enum_epoch_observe",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
