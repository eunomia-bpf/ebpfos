// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Diagnostic source with an existing allocation limit and live-object list. */
#include <linux/module.h>
#include <linux/slab.h>
#include <linux/list.h>
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#include <linux/delay.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#ifdef RT_DYNAMIC_PRESERVE
#include "preserved_epoch_types.h"
#include "migration-data.h"
#define v_epoch_old v_preserved_old
#define v_epoch_new v_preserved_new
#else
#include "owned_epoch_types.h"
#endif
#include "epoch_snapshot.h"
#define CAPACITY 32
#ifdef RT_DYNAMIC_PRESERVE
#define BYTES (GM_OLD_SIZE>GM_NEW_SIZE?GM_OLD_SIZE:GM_NEW_SIZE)
#else
#define BYTES 16
#endif
#define BODY __attribute__((__noinline__,optnone)) __visible
#define ENTRY BODY __attribute__((patchable_function_entry(5,0))) notrace
struct dyn_object {
 struct list_head node;
 unsigned long id;
 union {struct v_epoch_old old;struct v_epoch_new next;} value;
};
static LIST_HEAD(objects);
static struct kmem_cache *object_cache;
static unsigned long next_id=1;
static unsigned int live,layout,applies,undoes,native_conversions,commits;
static int hold,ready,fail_after,bad_count;
#ifdef RT_DYNAMIC_SPANS
static int overlap_population;
module_param(overlap_population,int,0600);
#endif
module_param(live,uint,0400);module_param(layout,uint,0400);
module_param(commits,uint,0400);module_param(applies,uint,0400);module_param(undoes,uint,0400);
module_param(native_conversions,uint,0400);module_param(hold,int,0600);
module_param(ready,int,0400);module_param(fail_after,int,0600);module_param(bad_count,int,0600);
#ifdef RT_DYNAMIC_PRESERVE
#include "preserved_epoch_fixture.h"
#endif
#ifdef RT_DYNAMIC_NESTED
#include "nested_epoch_fixture.h"
#endif
static unsigned long sum(bool wide)
{
 struct dyn_object *object;unsigned long result=0;
 list_for_each_entry(object,&objects,node)
  result+=wide?object->value.next.a+object->value.next.b:
   (unsigned long)object->value.old.a+object->value.old.b;
 return result;
}
static unsigned long add(unsigned long value,bool wide)
{
 struct dyn_object *object;
 list_for_each_entry(object,&objects,node)
 {
#ifdef RT_DYNAMIC_PRESERVE
  preserved_change(object);
#endif
  if(wide)object->value.next.a+=value;else object->value.old.a+=value;
#ifdef RT_DYNAMIC_NESTED
  nested_change(object,value,wide);
#endif
 }
 return sum(wide);
}
static unsigned long create(unsigned long seed,bool wide)
{
 struct dyn_object *object;
 if(live==CAPACITY)return 0;
 object=kmem_cache_zalloc(object_cache,GFP_KERNEL);if(!object)return 0;
 object->id=next_id++;
#ifdef RT_DYNAMIC_PRESERVE
 preserved_create(object);
#endif
 if(wide){object->value.next.a=seed;object->value.next.b=7;}
 else {object->value.old.a=seed;object->value.old.b=7;}
#ifdef RT_DYNAMIC_NESTED
 nested_create(object,seed,wide);
#endif
 list_add_tail(&object->node,&objects);++live;return object->id;
}
static unsigned long remove_object(unsigned long id)
{
 struct dyn_object *object,*next;
 list_for_each_entry_safe(object,next,&objects,node)if(!id||object->id==id){
  unsigned long removed=object->id;
#ifdef RT_DYNAMIC_PRESERVE
  preserved_remove(object);
#endif
  list_del(&object->node);--live;kmem_cache_free(object_cache,object);return removed;
 }
 return 0;
}
ENTRY unsigned long v_dyn_sum(unsigned long unused){return sum(false);}
ENTRY unsigned long v_dyn_add(unsigned long value){return add(value,false);}
ENTRY unsigned long v_dyn_create(unsigned long seed){return create(seed,false);}
ENTRY unsigned long v_dyn_remove(unsigned long id){return remove_object(id);}
BODY unsigned long v_dyn_sum_v1(unsigned long unused)
{
 if(READ_ONCE(hold)){WRITE_ONCE(ready,1);while(READ_ONCE(hold))msleep(10);WRITE_ONCE(ready,0);}
 return sum(false);
}
BODY unsigned long v_dyn_add_v1(unsigned long value){return add(value,false);}
BODY unsigned long v_dyn_create_v1(unsigned long seed){return create(seed,false);}
BODY unsigned long v_dyn_remove_v1(unsigned long id){return remove_object(id);}
BODY unsigned long v_dyn_sum_v2(unsigned long unused){return sum(true);}
BODY unsigned long v_dyn_add_v2(unsigned long value){return add(value,true);}
BODY unsigned long v_dyn_create_v2(unsigned long seed){return create(seed,true);}
BODY unsigned long v_dyn_remove_v2(unsigned long id){return remove_object(id);}
static const void *const entries[]={v_dyn_sum,v_dyn_add,v_dyn_create,v_dyn_remove};
const void *const *const ebpfos_native_entry_functions=entries;
const u32 ebpfos_native_entry_function_count=ARRAY_SIZE(entries);
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[]={4,4,4,4};
#else
static const u8 offsets[]={0,0,0,0};
#endif
const u8 *const ebpfos_native_entry_offsets=offsets;
NOKPROBE_SYMBOL(v_dyn_sum);NOKPROBE_SYMBOL(v_dyn_add);
NOKPROBE_SYMBOL(v_dyn_create);NOKPROBE_SYMBOL(v_dyn_remove);
struct frame {struct rt_epoch_population_header header;unsigned char data[CAPACITY*BYTES];};
static void *saved_objects[CAPACITY];
static unsigned char backup[CAPACITY*BYTES];
static struct rt_epoch_snapshot snapshot={.targets=saved_objects,.backup=backup,.capacity=CAPACITY,.record_bytes=BYTES
#ifdef RT_DYNAMIC_PRESERVE
 ,.preserved=preserved_ranges,.preserved_count=GM_PRESERVED_COUNT
#endif
};
static struct frame native_source,native_target;
static unsigned int saved_layout;
#ifdef RT_DYNAMIC_CAPTURE
#include "capture_epoch_fixture.h"
#endif
static int prepare(void *buffer,unsigned int bytes)
{
#ifdef RT_DYNAMIC_CAPTURE
 int error=capture_group();if(error)return error;
 error=rt_epoch_snapshot_prepare_captured(&snapshot,buffer,bytes);if(error)return error;
 saved_layout=layout;++applies;
 if(READ_ONCE(bad_count))((struct frame *)buffer)->header.count=CAPACITY+1;
 return 0;
#else
 struct frame *frame=buffer;struct dyn_object *object;
 snapshot.record_bytes=layout?sizeof(struct v_epoch_new):sizeof(struct v_epoch_old);
 snapshot.target_bytes=layout?sizeof(struct v_epoch_old):sizeof(struct v_epoch_new);
 snapshot.storage_bytes=sizeof(((struct dyn_object *)0)->value);
 int error=rt_epoch_snapshot_begin(&snapshot,buffer,bytes);if(error)return error;
 saved_layout=layout;++applies;
 list_for_each_entry(object,&objects,node){
  void *payload=&object->value;
#ifdef RT_DYNAMIC_SPANS
  if(READ_ONCE(overlap_population)&&snapshot.count==1)
   payload=(unsigned char *)saved_objects[0]+(overlap_population==2?BYTES/2:0);
#endif
  error=rt_epoch_snapshot_add(&snapshot,buffer,payload);if(error)return error;
 }
 rt_epoch_snapshot_finish(&snapshot,buffer);
#ifdef RT_DYNAMIC_PRESERVE
 error=preserved_frame(&snapshot,buffer);if(error)return error;
#endif
 if(READ_ONCE(bad_count))frame->header.count=CAPACITY+1;
 return 0;
#endif
}
static int commit(const void *buffer,unsigned int bytes,unsigned int reverse)
{
 const struct frame *frame=buffer;unsigned int i;int error;++commits;
 if(reverse>1)return -EINVAL;
 if(READ_ONCE(fail_after)){
  if(!snapshot.ready||rt_epoch_snapshot_frame_bytes(&snapshot,snapshot.target_bytes,bytes)||frame->header.count!=snapshot.count)return -EINVAL;
  for(i=0;i<snapshot.count;++i){
   rt_epoch_snapshot_write(&snapshot,snapshot.targets[i],frame->data+i*snapshot.target_bytes);
   if(READ_ONCE(fail_after)==i+1)return -ECANCELED;
  }
 }
 error=rt_epoch_snapshot_commit(&snapshot,buffer,bytes);
 if(!error)layout=reverse?0:1;return error;
}
static int restore(void)
{
 if(snapshot.ready){rt_epoch_snapshot_restore(&snapshot);layout=saved_layout;++undoes;}
 return 0;
}
extern int gm_migrate_generated(const void *,size_t,void *,size_t);
extern int gm_migrate_reverse_generated(const void *,size_t,void *,size_t);
static int conversion(unsigned int action,bool reverse)
{
#ifdef RT_DYNAMIC_CAPTURE
 if(action==RT_EPOCH_COLLECT_ONLY)return collect(&native_source,sizeof(native_source));
#endif
 unsigned int i;int error;
 unsigned int source=reverse?sizeof(struct v_epoch_new):sizeof(struct v_epoch_old);
 unsigned int target=reverse?sizeof(struct v_epoch_old):sizeof(struct v_epoch_new);
 unsigned int source_bytes=sizeof(native_source.header)+CAPACITY*source;
 unsigned int target_bytes=sizeof(native_target.header)+CAPACITY*target;
 if(action==RT_EPOCH_UNDO)return restore();
 if(action==RT_EPOCH_COMMIT_ONLY)return commit(&native_target,target_bytes,reverse);
 if(action!=RT_EPOCH_APPLY&&action!=RT_EPOCH_PREPARE_ONLY)return -EINVAL;
 error=prepare(&native_source,source_bytes);if(error)return error;
 if(native_source.header.count>CAPACITY)return -E2BIG;
 native_target.header=native_source.header;
 for(i=0;i<native_source.header.count;++i){
  ++native_conversions;
  error=reverse?gm_migrate_reverse_generated(native_source.data+i*source,source,native_target.data+i*target,target):
   gm_migrate_generated(native_source.data+i*source,source,native_target.data+i*target,target);
  if(error)return error;
 }
 return action==RT_EPOCH_PREPARE_ONLY?0:commit(&native_target,target_bytes,reverse);
}
#ifdef RT_DYNAMIC_GROUP
#include "group_epoch_fixture.h"
#else
static int group_conversion(unsigned int action,bool reverse){return conversion(action,reverse);}
#endif
BODY int v_dyn_forward(unsigned int action){return group_conversion(action,false);}
BODY int v_dyn_reverse(unsigned int action){return group_conversion(action,true);}
__bpf_kfunc_start_defs();
#ifdef RT_DYNAMIC_CAPTURE
__bpf_kfunc int bpf_v_dyn_collect(void *buffer,unsigned int buffer__sz){return collect(buffer,buffer__sz);}
#endif
__bpf_kfunc int bpf_v_dyn_prepare(void *buffer,unsigned int buffer__sz){return prepare(buffer,buffer__sz);}
__bpf_kfunc int bpf_v_dyn_commit(const void *buffer,unsigned int buffer__sz,unsigned int reverse){return commit(buffer,buffer__sz,reverse);}
__bpf_kfunc int bpf_v_dyn_restore(void){return restore();}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(dyn_kfunc_ids)
#ifdef RT_DYNAMIC_CAPTURE
BTF_ID_FLAGS(func,bpf_v_dyn_collect)
#endif
BTF_ID_FLAGS(func,bpf_v_dyn_prepare)
BTF_ID_FLAGS(func,bpf_v_dyn_commit)
BTF_ID_FLAGS(func,bpf_v_dyn_restore)
#ifdef RT_DYNAMIC_GROUP
BTF_ID_FLAGS(func,bpf_v_second_prepare)
#ifdef RT_DYNAMIC_CAPTURE
BTF_ID_FLAGS(func,bpf_v_second_collect)
#endif
BTF_ID_FLAGS(func,bpf_v_second_commit)
BTF_ID_FLAGS(func,bpf_v_second_restore)
#endif
BTF_KFUNCS_END(dyn_kfunc_ids)
static const struct btf_kfunc_id_set dyn_kfunc_set={.owner=THIS_MODULE,.set=&dyn_kfunc_ids};
static int create_set(const char *text,const struct kernel_param *unused)
{unsigned long value;int error=kstrtoul(text,10,&value);if(error)return error;return v_dyn_create(value)?0:-ENOMEM;}
static int remove_set(const char *text,const struct kernel_param *unused)
{unsigned long value;int error=kstrtoul(text,10,&value);if(error)return error;return v_dyn_remove(value)?0:-ENOENT;}
static int add_set(const char *text,const struct kernel_param *unused)
{unsigned long value;int error=kstrtoul(text,10,&value);if(error)return error;v_dyn_add(value);return 0;}
static int last_value(const char *text,const struct kernel_param *unused)
{unsigned long value;int error=kstrtoul(text,10,&value);struct dyn_object *last;if(error)return error;if(!live)return -ENOENT;last=list_last_entry(&objects,struct dyn_object,node);last->value.next.b=value;return 0;}
static const struct kernel_param_ops create_ops={.set=create_set},remove_ops={.set=remove_set},add_ops={.set=add_set},last_ops={.set=last_value};
module_param_cb(create,&create_ops,NULL,0200);module_param_cb(remove,&remove_ops,NULL,0200);
module_param_cb(add,&add_ops,NULL,0200);module_param_cb(last,&last_ops,NULL,0200);
struct observation {unsigned long id,address;unsigned char value[BYTES];};
static struct observation observed[CAPACITY];
static ssize_t population_read(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{
 struct dyn_object *object;unsigned int i=0;
 list_for_each_entry(object,&objects,node){observed[i].id=object->id;observed[i].address=(unsigned long)object;memcpy(observed[i].value,&object->value,BYTES);++i;}
 return simple_read_from_buffer(buffer,bytes,offset,observed,i*sizeof(observed[0]));
}
static ssize_t sum_read(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{char text[32];int count=scnprintf(text,sizeof(text),"%lu\n",v_dyn_sum(0));return simple_read_from_buffer(buffer,bytes,offset,text,count);}
static const struct proc_ops population_ops={.proc_read=population_read},sum_ops={.proc_read=sum_read};
static int __init start(void)
{
 int error=register_btf_kfunc_id_set(BPF_PROG_TYPE_TRACING,&dyn_kfunc_set);unsigned int i;
 if(error)return error;
 object_cache=kmem_cache_create("v_dynamic_epoch",sizeof(struct dyn_object),0,SLAB_NO_MERGE,NULL);
 if(!object_cache)return -ENOMEM;
 for(i=0;i<4;++i)if(!create(3,false))goto fail;
 if(!proc_create("dyn_epoch_population",0400,NULL,&population_ops))goto fail;
 if(!proc_create("dyn_epoch_sum",0400,NULL,&sum_ops)){remove_proc_entry("dyn_epoch_population",NULL);goto fail;}
#ifdef RT_DYNAMIC_GROUP
 if(second_init()){remove_proc_entry("dyn_epoch_sum",NULL);remove_proc_entry("dyn_epoch_population",NULL);goto fail;}
#endif
 return 0;
fail:while(live)remove_object(0);kmem_cache_destroy(object_cache);return -ENOMEM;
}
static void __exit finish(void)
{
#ifdef RT_DYNAMIC_GROUP
 remove_proc_entry("dyn_epoch_second",NULL);
#endif
 remove_proc_entry("dyn_epoch_population",NULL);remove_proc_entry("dyn_epoch_sum",NULL);while(live)remove_object(0);kmem_cache_destroy(object_cache);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");MODULE_DESCRIPTION("Dynamic scalar population epoch diagnostic");
