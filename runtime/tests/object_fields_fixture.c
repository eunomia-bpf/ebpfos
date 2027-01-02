// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/mutex.h>
#include <linux/spinlock.h>
#include <linux/refcount.h>
#include <linux/list.h>
#include "object_side.h"
#ifdef RT_DF_ORACLE
#define DF_LOGICAL 1
#endif
#define DF_TYPES_ONLY
#define DF_SHARED_DEFINE
#include "object_fields_source.h"
#define COUNT 16
#define SIDE_ID 0x56444631UL
struct object {
	spinlock_t lock;
	refcount_t refs;
	struct list_head node;
	struct rt_df_state state;
	struct rt_df_state *alias;
	struct rt_df_owner owner;
	unsigned long last;
	bool live;
};
static struct object objects[COUNT];
static DEFINE_MUTEX(owner_lock);
static int guard_word = 19;
static unsigned int constructed, destroyed;
static int fail_ctor;
module_param(constructed, uint, 0400); module_param(destroyed, uint, 0400);
module_param(fail_ctor, int, 0600);
extern unsigned long rt_df_step(struct rt_df_owner *, unsigned long);
extern unsigned long rt_df_step_next(struct rt_df_owner *, unsigned long);
#if defined(RT_DF_MIXED) && defined(RT_DF_ORACLE)
extern unsigned long rt_df_step_original(struct rt_df_owner *, unsigned long);
#endif
#if !defined(RT_DF_ORACLE) && !defined(RT_DF_PLAIN)
extern int rt_df_init(void *, void *, void *);
struct rt_df_view {struct rt_df_state *original; unsigned long extra;};
static int construct(void *object, void *data, void *context)
{
	if (fail_ctor) return -ECANCELED;
	int error = rt_df_init(object, data, context);
	if (!error) ++constructed;
	return error;
}
static void destroy(void *object, void *data) { ++destroyed; }
static const struct rt_side_layout layout = {
	.id = SIDE_ID, .version = 1, .bytes = sizeof(struct rt_df_view),
	.init = construct, .destroy = destroy,
};
#endif
static int first(struct object *p)
{
#if !defined(RT_DF_ORACLE) && !defined(RT_DF_PLAIN)
	void *data;
	int error = rt_side_first(&p->state, &layout, GFP_KERNEL, NULL, &data);
	if (error) return error;
	p->owner.private_data = data;
#endif
	return 0;
}
static const void *const entries[] = {rt_df_step};
const void *const *const ebpfos_native_entry_functions = entries;
const u32 ebpfos_native_entry_function_count = ARRAY_SIZE(entries);
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[] = {4};
#else
static const u8 offsets[] = {0};
#endif
const u8 *const ebpfos_native_entry_offsets = offsets;
static int forget(struct object *p)
{
	p->owner.private_data = NULL;
#if !defined(RT_DF_ORACLE) && !defined(RT_DF_PLAIN)
	rt_side_forget(&p->state, SIDE_ID);
#endif
	p->live = false;
	return 0;
}
static ssize_t control(struct file *file, const char __user *buffer, size_t bytes, loff_t *offset)
{
	char text[96],name[24];unsigned int slot;unsigned long amount;
	if (!bytes || bytes >= sizeof(text)) return -EINVAL;
	if (copy_from_user(text, buffer, bytes)) return -EFAULT;
	text[bytes] = 0;
	if (sscanf(text,"%23s %u %lu",name,&slot,&amount) != 3 || slot >= COUNT) return -EINVAL;
	mutex_lock(&owner_lock);
	struct object *p = &objects[slot];int error = 0;
	if (!strcmp(name,"create")) {
		if (p->live) {error = -EEXIST; goto out;}
		memset(p,0,sizeof(*p));spin_lock_init(&p->lock);refcount_set(&p->refs,1);INIT_LIST_HEAD(&p->node);
		p->state.value = amount;p->state.guard = slot%2 ? &guard_word : NULL;
		p->state.untouched.first = 19 + slot;p->state.untouched.second = 23;
#if defined(RT_DF_ORACLE) && !defined(RT_DF_PLAIN)
		p->state.extra = 11;
#endif
		p->alias = &p->state;p->owner = (struct rt_df_owner){29,&p->state,31};p->live = true;
	} else if (!p->live) error = -ENOENT;
	else if (!strcmp(name,"first")) error = first(p);
	else if (!strcmp(name,"original")) p->alias->value += amount;
	else if (!strcmp(name,"run")) p->last = rt_df_step(&p->owner,amount);
#ifdef RT_DF_ORACLE
	else if (!strcmp(name,"run_next")) p->last = rt_df_step_next(&p->owner,amount);
#ifdef RT_DF_MIXED
	else if (!strcmp(name,"original_method")) p->last = rt_df_step_original(&p->owner,amount);
#endif
#endif
	else if (!strcmp(name,"return")) p->owner.private_data = p->alias;
	else if (!strcmp(name,"free")) error = forget(p);
	else error = -EINVAL;
out:
	mutex_unlock(&owner_lock);return error ? error : bytes;
}
struct wire {u64 slot,address,value,extra,guard,first,second,prefix,suffix,last;};
static ssize_t values(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{
	struct wire *data = kcalloc(COUNT,sizeof(*data),GFP_KERNEL);
	unsigned int count = 0;int error = 0;
	if (!data) return -ENOMEM;
	mutex_lock(&owner_lock);
	for (unsigned int i=0;i<COUNT;++i) {
		struct object *p = &objects[i];if (!p->live) continue;
		if (p->alias != &p->state || refcount_read(&p->refs) != 1 || !list_empty(&p->node) || !spin_trylock(&p->lock)) {error=-EUCLEAN;break;}
		spin_unlock(&p->lock);unsigned long extra;
#ifdef RT_DF_PLAIN
		extra = 0;
#elif defined(RT_DF_ORACLE)
		extra = p->state.extra;
#else
		if (p->owner.private_data && p->owner.private_data != p->alias) {
			struct rt_df_view *view = p->owner.private_data;
			if (view->original != p->alias) {error=-EUCLEAN;break;}
			extra = view->extra;
		} else extra = 0;
#endif
		data[count++] = (struct wire){i,(unsigned long)p->alias,p->alias->value,extra,
			p->alias->guard != NULL,p->alias->untouched.first,p->alias->untouched.second,
			p->owner.prefix,p->owner.suffix,p->last};
	}
	mutex_unlock(&owner_lock);
	ssize_t result = error ? error : simple_read_from_buffer(buffer,bytes,offset,data,count*sizeof(*data));
	kfree(data);return result;
}
static const struct proc_ops control_ops = {.proc_write=control},value_ops = {.proc_read=values};
#ifdef RT_DF_MIXED
#if !defined(RT_DF_ORACLE) && !defined(RT_DF_PLAIN)
extern unsigned long __side_rt_df_shared_extra;
#endif
static ssize_t shared_values(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{
#ifdef RT_DF_OFFSETS
	u64 data[4];
#else
	u64 data[2];
#endif
	mutex_lock(&owner_lock);
	data[0] = rt_df_shared.value;
#ifdef RT_DF_ORACLE
	data[1] = rt_df_shared.extra;
#else
	data[1] = __side_rt_df_shared_extra;
#endif
#ifdef RT_DF_OFFSETS
	data[2] = rt_df_offsets.a;
	data[3] = rt_df_offsets.b;
#endif
	mutex_unlock(&owner_lock);
	return simple_read_from_buffer(buffer,bytes,offset,data,sizeof(data));
}
static const struct proc_ops shared_ops = {.proc_read=shared_values};
#endif
static int __init start(void)
{
	if (!proc_create("object_fields_control",0200,NULL,&control_ops)) return -ENOMEM;
	if (!proc_create("object_fields_values",0400,NULL,&value_ops)) {remove_proc_entry("object_fields_control",NULL);return -ENOMEM;}
#ifdef RT_DF_MIXED
	if (!proc_create("object_fields_shared",0400,NULL,&shared_ops)) {
		remove_proc_entry("object_fields_values",NULL);remove_proc_entry("object_fields_control",NULL);return -ENOMEM;
	}
#endif
	return 0;
}
static void __exit finish(void)
{
	remove_proc_entry("object_fields_control",NULL);remove_proc_entry("object_fields_values",NULL);
#ifdef RT_DF_MIXED
	remove_proc_entry("object_fields_shared",NULL);
#endif
	for (unsigned int i=0;i<COUNT;++i) if (objects[i].live) forget(&objects[i]);
}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Cached object field lowering, Native source oracle and L1 versions");
