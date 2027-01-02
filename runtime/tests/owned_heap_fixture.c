// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Native population adapters; the original typed bodies are another C unit. */
#include <linux/module.h>
#include <linux/slab.h>
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#include <linux/delay.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include "epoch_snapshot.h"
#define CAPACITY 32
#define BYTES 16
#define BODY __attribute__((__noinline__)) __visible
unsigned int v_heap_live;
void *v_heap_values[CAPACITY];
struct live_object {unsigned long id;void *payload;};
static struct live_object *objects[CAPACITY];
static struct kmem_cache *object_cache;
static unsigned long next_id=1;
static unsigned int layout,applies,undoes,commits,native_conversions;
static int hold,ready,fail_after,bad_count;
module_param_named(live,v_heap_live,uint,0400);
module_param(layout,uint,0400);module_param(applies,uint,0400);module_param(undoes,uint,0400);
module_param(commits,uint,0400);module_param(native_conversions,uint,0400);
module_param(hold,int,0600);module_param(ready,int,0400);
module_param(fail_after,int,0600);module_param(bad_count,int,0600);
void *v_heap_alloc(unsigned long bytes){return kzalloc(bytes,GFP_KERNEL);}
unsigned long v_heap_insert(void *payload)
{
 struct live_object *object=kmem_cache_zalloc(object_cache,GFP_KERNEL);
 if(!object){kfree(payload);return 0;}
 object->id=next_id++;object->payload=payload;
 objects[v_heap_live]=object;v_heap_values[v_heap_live++]=payload;return object->id;
}
unsigned long v_heap_remove(unsigned long id)
{
 for(unsigned int i=0;i<v_heap_live;++i)if(!id||objects[i]->id==id){
  struct live_object *object=objects[i];unsigned long removed=object->id;
  kfree(object->payload);kmem_cache_free(object_cache,object);--v_heap_live;
  memmove(objects+i,objects+i+1,(v_heap_live-i)*sizeof(*objects));
  memmove(v_heap_values+i,v_heap_values+i+1,(v_heap_live-i)*sizeof(*v_heap_values));return removed;
 }
 return 0;
}
void v_heap_pause(void)
{if(READ_ONCE(hold)){WRITE_ONCE(ready,1);while(READ_ONCE(hold))msleep(10);WRITE_ONCE(ready,0);}}
extern unsigned long v_dyn_sum(unsigned long),v_dyn_add(unsigned long),v_dyn_create(unsigned long),v_dyn_remove(unsigned long);
NOKPROBE_SYMBOL(v_dyn_sum);NOKPROBE_SYMBOL(v_dyn_add);NOKPROBE_SYMBOL(v_dyn_create);NOKPROBE_SYMBOL(v_dyn_remove);
#ifdef HEAP_PRIVATE_ALLOC
extern unsigned long v_dyn_create_peer(unsigned long);
NOKPROBE_SYMBOL(v_dyn_create_peer);
#endif
static const void *const entries[]={v_dyn_sum,v_dyn_add,v_dyn_create,v_dyn_remove,
#ifdef HEAP_PRIVATE_ALLOC
v_dyn_create_peer,
#endif
};
const void *const *const ebpfos_native_entry_functions=entries;
const u32 ebpfos_native_entry_function_count=ARRAY_SIZE(entries);
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[ARRAY_SIZE(entries)]={[0 ... ARRAY_SIZE(entries)-1]=4};
#else
static const u8 offsets[ARRAY_SIZE(entries)]={};
#endif
const u8 *const ebpfos_native_entry_offsets=offsets;
struct frame {struct rt_epoch_population_header header;unsigned char data[CAPACITY*BYTES];};
static void *targets[CAPACITY];static unsigned char backup[CAPACITY*BYTES];
static struct rt_epoch_snapshot snapshot={.targets=targets,.backup=backup,.capacity=CAPACITY,.record_bytes=BYTES};
static struct frame source,target;static unsigned int saved_layout;
static int prepare(void *buffer,unsigned int bytes)
{
 int error=rt_epoch_snapshot_begin(&snapshot,buffer,bytes);if(error)return error;
 saved_layout=layout;++applies;
 for(unsigned int i=0;i<v_heap_live;++i){error=rt_epoch_snapshot_add(&snapshot,buffer,v_heap_values[i]);if(error)return error;}
 rt_epoch_snapshot_finish(&snapshot,buffer);
 if(READ_ONCE(bad_count))((struct frame *)buffer)->header.count=CAPACITY+1;return 0;
}
static int commit(const void *buffer,unsigned int bytes,unsigned int reverse)
{
 const struct frame *frame=buffer;int error;++commits;
 if(reverse>1||!snapshot.ready||bytes!=sizeof(*frame)||frame->header.count!=snapshot.count)return -EINVAL;
 if(READ_ONCE(fail_after))for(unsigned int i=0;i<snapshot.count;++i){
  rt_epoch_snapshot_copy(&snapshot,snapshot.targets[i],frame->data+i*BYTES);
  if(READ_ONCE(fail_after)==i+1)return -ECANCELED;
 }
 error=rt_epoch_snapshot_commit(&snapshot,buffer,bytes);if(!error)layout=reverse?0:1;return error;
}
static int restore(void)
{if(snapshot.ready){rt_epoch_snapshot_restore(&snapshot);layout=saved_layout;++undoes;}return 0;}
extern int gm_migrate_generated(const void *,size_t,void *,size_t),gm_migrate_reverse_generated(const void *,size_t,void *,size_t);
static int convert(unsigned int action,bool reverse)
{
 int error;
 if(action==RT_EPOCH_UNDO)return restore();if(action!=RT_EPOCH_APPLY)return -EINVAL;
 error=prepare(&source,sizeof(source));if(error)return error;if(source.header.count>CAPACITY)return -E2BIG;
 target.header=source.header;
 for(unsigned int i=0;i<source.header.count;++i){++native_conversions;
  error=reverse?gm_migrate_reverse_generated(source.data+i*BYTES,BYTES,target.data+i*BYTES,BYTES):
   gm_migrate_generated(source.data+i*BYTES,BYTES,target.data+i*BYTES,BYTES);if(error)return error;
 }
 return commit(&target,sizeof(target),reverse);
}
BODY int v_dyn_forward(unsigned int action){return convert(action,false);}
BODY int v_dyn_reverse(unsigned int action){return convert(action,true);}
__bpf_kfunc_start_defs();
__bpf_kfunc int bpf_v_dyn_prepare(void *buffer,unsigned int buffer__sz){return prepare(buffer,buffer__sz);}
__bpf_kfunc int bpf_v_dyn_commit(const void *buffer,unsigned int buffer__sz,unsigned int reverse){return commit(buffer,buffer__sz,reverse);}
__bpf_kfunc int bpf_v_dyn_restore(void){return restore();}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(heap_kfunc_ids)
BTF_ID_FLAGS(func,bpf_v_dyn_prepare)
BTF_ID_FLAGS(func,bpf_v_dyn_commit)
BTF_ID_FLAGS(func,bpf_v_dyn_restore)
BTF_KFUNCS_END(heap_kfunc_ids)
static const struct btf_kfunc_id_set heap_kfunc_set={.owner=THIS_MODULE,.set=&heap_kfunc_ids};
#ifdef HEAP_PRIVATE_ALLOC
static unsigned int primary_allocations,peer_allocations;
module_param(primary_allocations,uint,0400);module_param(peer_allocations,uint,0400);
#endif
static int create_set(const char *text,const struct kernel_param *unused)
{unsigned long value;int error=kstrtoul(text,10,&value);if(error)return error;if(!v_dyn_create(value))return -ENOMEM;
#ifdef HEAP_PRIVATE_ALLOC
 ++primary_allocations;
#endif
 return 0;}
#ifdef HEAP_PRIVATE_ALLOC
static int peer_set(const char *text,const struct kernel_param *unused)
{unsigned long value;int error=kstrtoul(text,10,&value);if(error)return error;if(!v_dyn_create_peer(value))return -ENOMEM;++peer_allocations;return 0;}
static const struct kernel_param_ops peer_ops={.set=peer_set};
module_param_cb(create_peer,&peer_ops,NULL,0200);
#endif
static int remove_set(const char *text,const struct kernel_param *unused)
{unsigned long value;int error=kstrtoul(text,10,&value);if(error)return error;return v_dyn_remove(value)?0:-ENOENT;}
static int add_set(const char *text,const struct kernel_param *unused)
{unsigned long value;int error=kstrtoul(text,10,&value);if(error)return error;v_dyn_add(value);return 0;}
static int last_set(const char *text,const struct kernel_param *unused)
{unsigned long value;int error=kstrtoul(text,10,&value);if(error)return error;if(!v_heap_live)return -ENOENT;memcpy((char *)v_heap_values[v_heap_live-1]+8,&value,8);return 0;}
static const struct kernel_param_ops create_ops={.set=create_set},remove_ops={.set=remove_set},add_ops={.set=add_set},last_ops={.set=last_set};
module_param_cb(create,&create_ops,NULL,0200);module_param_cb(remove,&remove_ops,NULL,0200);
module_param_cb(add,&add_ops,NULL,0200);module_param_cb(last,&last_ops,NULL,0200);
struct observation {unsigned long id,address;unsigned char value[BYTES];};
static struct observation observed[CAPACITY];
static ssize_t population_read(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{
 for(unsigned int i=0;i<v_heap_live;++i){observed[i].id=objects[i]->id;observed[i].address=(unsigned long)objects[i];memcpy(observed[i].value,v_heap_values[i],BYTES);}
 return simple_read_from_buffer(buffer,bytes,offset,observed,v_heap_live*sizeof(observed[0]));
}
static unsigned long heap_addresses[CAPACITY];
static ssize_t heap_read(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{
 for(unsigned int i=0;i<v_heap_live;++i)heap_addresses[i]=(unsigned long)v_heap_values[i];
 return simple_read_from_buffer(buffer,bytes,offset,heap_addresses,v_heap_live*sizeof(heap_addresses[0]));
}
static const struct proc_ops heap_ops={.proc_read=heap_read};
/* Invoke an opaque lifetime entry without holding the module-parameter lock.
 * An absent ID keeps this frame diagnostic from changing the live population. */
static ssize_t remove_probe_read(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{return v_dyn_remove(~0UL)?-EINVAL:-ENOENT;}
static const struct proc_ops remove_probe_ops={.proc_read=remove_probe_read};
static ssize_t sum_read(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{char text[32];int count=scnprintf(text,sizeof(text),"%lu\n",v_dyn_sum(0));return simple_read_from_buffer(buffer,bytes,offset,text,count);}
static const struct proc_ops population_ops={.proc_read=population_read},sum_ops={.proc_read=sum_read};
static int __init start(void)
{
 int error=register_btf_kfunc_id_set(BPF_PROG_TYPE_TRACING,&heap_kfunc_set);if(error)return error;
 object_cache=kmem_cache_create("v_owned_heap",sizeof(struct live_object),0,SLAB_NO_MERGE,NULL);if(!object_cache)return -ENOMEM;
 for(unsigned int i=0;i<4;++i)if(!v_dyn_create(3))goto fail;
 if(!proc_create("dyn_epoch_population",0400,NULL,&population_ops))goto fail;
 if(!proc_create("dyn_epoch_sum",0400,NULL,&sum_ops)){remove_proc_entry("dyn_epoch_population",NULL);goto fail;}
 if(!proc_create("dyn_epoch_heap_addresses",0400,NULL,&heap_ops)){remove_proc_entry("dyn_epoch_sum",NULL);remove_proc_entry("dyn_epoch_population",NULL);goto fail;}
 if(!proc_create("dyn_epoch_remove_probe",0400,NULL,&remove_probe_ops)){remove_proc_entry("dyn_epoch_heap_addresses",NULL);remove_proc_entry("dyn_epoch_sum",NULL);remove_proc_entry("dyn_epoch_population",NULL);goto fail;}
 return 0;
fail:while(v_heap_live)v_heap_remove(0);kmem_cache_destroy(object_cache);return -ENOMEM;
}
static void __exit finish(void)
{remove_proc_entry("dyn_epoch_remove_probe",NULL);remove_proc_entry("dyn_epoch_heap_addresses",NULL);remove_proc_entry("dyn_epoch_population",NULL);remove_proc_entry("dyn_epoch_sum",NULL);while(v_heap_live)v_heap_remove(0);kmem_cache_destroy(object_cache);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");MODULE_DESCRIPTION("Original-source owned heap epoch diagnostic");
