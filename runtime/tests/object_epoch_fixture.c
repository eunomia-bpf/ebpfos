// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Native owner protocol for first-access conversion; ordinary methods are direct. */
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/mutex.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include "enum_epoch_types.h"
#include "epoch_snapshot.h"
#include "object_epoch.h"
#define COUNT 64
#define BODY __attribute__((__noinline__,optnone)) __visible
#define ENTRY BODY __attribute__((patchable_function_entry(5,0))) notrace
struct object {struct rt_epoch_object tag;unsigned int live,active;union {struct v_enum_old old;struct v_enum_new next;} data;};
static struct object objects[COUNT],*pending_object,*held;
static DEFINE_MUTEX(owner_lock);
static DECLARE_COMPLETION(entered);
static DECLARE_COMPLETION(released);
static DECLARE_COMPLETION(finished);
static struct task_struct *holder;
static unsigned long held_step;
static unsigned int conversions,prepares,commits,restores;
static int fail_commit,fail_prepare;
module_param(conversions,uint,0400);module_param(prepares,uint,0400);
module_param(commits,uint,0400);module_param(restores,uint,0400);module_param(fail_commit,int,0600);module_param(fail_prepare,int,0600);
static const enum v_old_status old_values[]={V_OLD_IDLE,V_OLD_READY,V_OLD_BUSY};
static const enum v_new_status new_values[]={V_NEW_IDLE,V_NEW_READY,V_NEW_BUSY};
/* Neither ordinary body reads the version tag or calls migration. */
BODY unsigned long object_old_step(struct object *p,unsigned long step)
{
 p->data.old.count+=step;
 switch(p->data.old.status){case V_OLD_IDLE:p->data.old.status=V_OLD_READY;break;
 case V_OLD_READY:p->data.old.status=V_OLD_BUSY;break;case V_OLD_BUSY:p->data.old.status=V_OLD_IDLE;break;}
 return p->data.old.count;
}
BODY unsigned long object_new_step(struct object *p,unsigned long step)
{
 p->data.next.count+=step;
 switch(p->data.next.status){case V_NEW_IDLE:p->data.next.status=V_NEW_READY;break;
 case V_NEW_READY:p->data.next.status=V_NEW_BUSY;break;case V_NEW_BUSY:p->data.next.status=V_NEW_IDLE;break;}
 return p->data.next.count;
}
BODY unsigned long object_old_hold(struct object *p,unsigned long step)
{complete(&entered);wait_for_completion(&released);return object_old_step(p,step);}
static int hold_thread(void *unused)
{object_old_hold(held,held_step);mutex_lock(&owner_lock);--held->active;mutex_unlock(&owner_lock);complete(&finished);return 0;}
struct frame {struct rt_epoch_population_header header;unsigned char data[16];};
static struct frame source_frame,target_frame;
static unsigned char backup[16];static void *targets[1];
static struct rt_epoch_snapshot snapshot={.targets=targets,.backup=backup,.capacity=1,.record_bytes=16};
static int prepare(void *buffer,unsigned int bytes)
{
 ++prepares;
 int error=rt_epoch_snapshot_begin(&snapshot,buffer,bytes);if(error)return error;
 if(!pending_object)return -EINVAL;
 error=rt_epoch_snapshot_add(&snapshot,buffer,&pending_object->data);if(error)return error;
 rt_epoch_snapshot_finish(&snapshot,buffer);return 0;
}
static int commit(const void *buffer,unsigned int bytes,unsigned int reverse)
{
 if(!pending_object||reverse>1)return -EINVAL;
 if(fail_commit){memcpy(&pending_object->data,rt_epoch_const_records(buffer),8);return -ECANCELED;}
 int error=rt_epoch_snapshot_commit(&snapshot,buffer,bytes);if(!error)++commits;return error;
}
static int restore(void){++restores;rt_epoch_snapshot_restore(&snapshot);return 0;}
extern int gm_migrate_generated(const void *,size_t,void *,size_t);
extern int gm_migrate_reverse_generated(const void *,size_t,void *,size_t);
static int convert(unsigned int action,bool reverse)
{
 if(action==RT_EPOCH_UNDO)return restore();
 if(action!=RT_EPOCH_APPLY)return -EINVAL;
 int error=prepare(&source_frame,sizeof(source_frame));if(error)return error;
 target_frame.header=source_frame.header;++conversions;
 error=reverse?gm_migrate_reverse_generated(source_frame.data,16,target_frame.data,16):
  gm_migrate_generated(source_frame.data,16,target_frame.data,16);
 return error?error:commit(&target_frame,sizeof(target_frame),reverse);
}
ENTRY int v_object_forward(unsigned int action){return convert(action,false);}
ENTRY int v_object_reverse(unsigned int action){return convert(action,true);}
BODY int v_object_forward_native(unsigned int action){return convert(action,false);}
BODY int v_object_reverse_native(unsigned int action){return convert(action,true);}
static const void *const entries[]={v_object_forward,v_object_reverse};
const void *const *const ebpfos_native_entry_functions=entries;
const u32 ebpfos_native_entry_function_count=ARRAY_SIZE(entries);
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[]={4,4};
#else
static const u8 offsets[]={0,0};
#endif
const u8 *const ebpfos_native_entry_offsets=offsets;
NOKPROBE_SYMBOL(v_object_forward);NOKPROBE_SYMBOL(v_object_reverse);
__bpf_kfunc_start_defs();
__bpf_kfunc int bpf_v_object_prepare(void *buffer,unsigned int buffer__sz){return prepare(buffer,buffer__sz);}
__bpf_kfunc int bpf_v_object_commit(const void *buffer,unsigned int buffer__sz,unsigned int reverse){return commit(buffer,buffer__sz,reverse);}
__bpf_kfunc int bpf_v_object_restore(void){return restore();}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(object_kfuncs)
BTF_ID_FLAGS(func,bpf_v_object_prepare)
BTF_ID_FLAGS(func,bpf_v_object_commit)
BTF_ID_FLAGS(func,bpf_v_object_restore)
BTF_KFUNCS_END(object_kfuncs)
static const struct btf_kfunc_id_set object_set={.owner=THIS_MODULE,.set=&object_kfuncs};
static int action(void *opaque,unsigned int mode)
{
 bool reverse=*(bool *)opaque;
 /* An early APPLY failure must never restore a previous object's snapshot. */
 if(mode==RT_EPOCH_APPLY){snapshot.ready=0;if(fail_prepare)return -EFAULT;}
 return reverse?v_object_reverse(mode):v_object_forward(mode);
}
static int first_access(struct object *p,unsigned long long version)
{
 if(version!=1&&version!=2)return -EINVAL;
 if(p->active)return -EBUSY;
 bool reverse=version==1;pending_object=p;
 int error=rt_epoch_object_migrate(&p->tag,reverse?2:1,version,action,&reverse);
 pending_object=NULL;return error;
}
static int release_holder(void)
{
 mutex_lock(&owner_lock);struct task_struct *task=holder;
 if(!task){mutex_unlock(&owner_lock);return -ENOENT;}
 complete(&released);mutex_unlock(&owner_lock);wait_for_completion(&finished);kthread_stop_put(task);
 mutex_lock(&owner_lock);holder=NULL;mutex_unlock(&owner_lock);return 0;
}
static ssize_t control_write(struct file *file,const char __user *buffer,size_t bytes,loff_t *offset)
{
 char text[128],name[24];unsigned int slot=0;unsigned long long a=0,b=0;
 if(!bytes||bytes>=sizeof(text))return -EINVAL;
 if(copy_from_user(text,buffer,bytes))return -EFAULT;text[bytes]=0;
 int fields=sscanf(text,"%23s %u %llu %llu",name,&slot,&a,&b);
 if(fields<1)return -EINVAL;
 if(!strcmp(name,"release")){int error=release_holder();return error?error:bytes;}
 if(fields<2||slot>=COUNT)return -EINVAL;
 mutex_lock(&owner_lock);struct object *p=&objects[slot];int error=0;
 if(!strcmp(name,"create")){
  if(fields!=4||p->live||(a!=1&&a!=2)||(a==1&&b>U32_MAX)){error=-EINVAL;goto out;}
  memset(&p->data,0,sizeof(p->data));p->live=1;p->active=0;rt_epoch_object_init(&p->tag,a);
  if(a==1){p->data.old.count=b;p->data.old.status=old_values[slot%3];}
  else {p->data.next.count=b;p->data.next.status=new_values[slot%3];}
 }else if(!p->live)error=-ENOENT;
 else if(!strcmp(name,"first"))error=fields>=3?first_access(p,a):-EINVAL;
 else if(p->active)error=-EBUSY;
 else if(!strcmp(name,"free")){rt_epoch_object_forget(&p->tag);p->live=0;memset(&p->data,0xcc,sizeof(p->data));}
 else if(!strcmp(name,"old")){object_old_step(p,a);}
 else if(!strcmp(name,"new")){object_new_step(p,a);}
 else if(!strcmp(name,"invalid_old"))p->data.old.status=999;
 else if(!strcmp(name,"repair_old"))p->data.old.status=old_values[slot%3];
 else if(!strcmp(name,"count_new"))p->data.next.count=a;
 else if(!strcmp(name,"hold")){
  if(holder){error=-EBUSY;goto out;}
  held=p;held_step=a;reinit_completion(&entered);reinit_completion(&released);reinit_completion(&finished);++p->active;
  holder=kthread_run(hold_thread,NULL,"object_epoch_hold");
  if(IS_ERR(holder)){error=PTR_ERR(holder);holder=NULL;--p->active;goto out;}
  get_task_struct(holder);wait_for_completion(&entered);
 }else error=-EINVAL;
 out:mutex_unlock(&owner_lock);return error?error:bytes;
}
struct wire {u64 slot,version,address;unsigned char data[16];};
static ssize_t values_read(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{
 struct wire *data=kcalloc(COUNT,sizeof(*data),GFP_KERNEL);if(!data)return -ENOMEM;
 unsigned int count=0;mutex_lock(&owner_lock);
 for(unsigned int i=0;i<COUNT;++i)if(objects[i].live){
  data[count].slot=i;data[count].version=objects[i].tag.version;data[count].address=(unsigned long)&objects[i].data;
  memcpy(data[count].data,&objects[i].data,16);++count;
 }
 mutex_unlock(&owner_lock);ssize_t result=simple_read_from_buffer(buffer,bytes,offset,data,count*sizeof(*data));kfree(data);return result;
}
static const struct proc_ops control_ops={.proc_write=control_write},values_ops={.proc_read=values_read};
static int __init start(void)
{
 int error=register_btf_kfunc_id_set(BPF_PROG_TYPE_TRACING,&object_set);if(error)return error;
 if(!proc_create("object_epoch_control",0200,NULL,&control_ops))return -ENOMEM;
 if(!proc_create("object_epoch_values",0400,NULL,&values_ops)){remove_proc_entry("object_epoch_control",NULL);return -ENOMEM;}
 return 0;
}
static void __exit finish(void)
{if(holder)release_holder();remove_proc_entry("object_epoch_control",NULL);remove_proc_entry("object_epoch_values",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");MODULE_DESCRIPTION("Owned object first-access migration diagnostic");
