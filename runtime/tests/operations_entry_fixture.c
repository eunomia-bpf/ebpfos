// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Source-built object lifetime controls; not Linux-source admissions. */
#include <linux/module.h>
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/slab.h>
#include <linux/delay.h>
#include <linux/atomic.h>
#include <linux/btf_ids.h>
#include <linux/bpf_operations.h>
#ifdef V_OPS_SYSCALL_HOLDER
#include <linux/file.h>
#include <asm/ptrace.h>
#endif
#include <linux/ebpfos_operations.h>
#ifdef V_OPS_FUNCTION_VIEW_TEST
#include <linux/ebpfos_ptview.h>
#include <asm/pgtable_types.h>
static u8 native_function_entry[5];
#endif
#ifdef V_OPS_TEXT_UPDATE_TEST
#include <linux/ftrace.h>
#include <linux/memory.h>
#include <asm/text-patching.h>
#include "entry_slot_instruction.h"
#endif
#ifdef V_OPS_SHARED_TEXT_TEST
#include <linux/ftrace.h>
#include <linux/kprobes.h>
#include <linux/ebpfos_ptview.h>
#endif
#ifdef V_OPS_DEFERRED_HOLDER
#include <linux/workqueue.h>
#include <linux/completion.h>
#endif
#ifdef V_OPS_NO_ENTRY
#include <linux/ebpfos_ptview.h>
#define BODY __attribute__((__noinline__,optnone,no_instrument_function)) __visible
#else
#define BODY __attribute__((__noinline__,optnone)) __visible
#endif
#define STEP 0x400
#define OTHER 0x401
static int hold;
static atomic_t ready = ATOMIC_INIT(0);
module_param(hold, int, 0600);
struct v_operations {
#ifdef V_OPS_PADDING
 unsigned int state;
#endif
 long (*step)(long);
#ifdef V_OPS_PADDING
 unsigned char padding[7];
#endif
 long (*other)(long);
#ifdef V_OPS_DEFERRED_HOLDER
 struct delayed_work work;
 struct timer_list timer;
 struct completion work_done, timer_done;
 long work_result, timer_result;
#endif
};
#ifdef V_OPS_METHOD_NAMES
#ifdef V_OPS_METHOD_SWAP
long v_ops_step(long value) __asm__("v_ops_other");
long v_ops_other(long value) __asm__("v_ops_step");
#else
long v_ops_step(long value) __asm__("v_ops_native_step");
long v_ops_other(long value) __asm__("v_ops_native_other");
#endif
#endif
#ifdef V_OPS_SELECTED_SOURCE
#ifndef ORIGINAL_STEP
#define ORIGINAL_STEP 330
#endif
#define ORIGINAL_OTHER 440
#else
#define ORIGINAL_STEP 30
#define ORIGINAL_OTHER 40
#endif
#ifdef V_OPS_NATIVE_RETURN
typedef long (*v_returned_method)(long);
static __attribute__((__noinline__,optnone)) long returned_method(long value)
{ return value+ORIGINAL_STEP; }
BODY v_returned_method v_ops_make_callback(void)
{
 v_returned_method method=returned_method;
 asm volatile("" : "+r"(method));
 return method;
}
#endif
#ifdef V_OPS_PRIVATE_STEP
#define STEP_BODY static __attribute__((__noinline__,optnone))
#elif defined(V_OPS_WEAK_STEP)
#define STEP_BODY __attribute__((__weak__)) BODY
#else
#define STEP_BODY BODY
#endif
#ifdef V_OPS_ARGUMENT_RESULT
__attribute__((__noinline__)) __visible long v_ops_constant_result(long value)
{
#ifdef V_OPS_SELECTED_SOURCE
 return value+300;
#else
 return value;
#endif
}
static const struct {long (*run)(long);} v_ops_result_methods __attribute__((used)) = {
 .run=v_ops_constant_result,
};
__attribute__((__noinline__)) __visible long v_ops_step(long value)
{ return v_ops_result_methods.run(value)+30; }
#elif defined(V_OPS_CONSTANT_RESULT)
BODY long v_ops_constant_result(void) { return ORIGINAL_STEP; }
__attribute__((__noinline__)) __visible long v_ops_step(long value)
{ return value+v_ops_constant_result(); }
#elif defined(V_OPS_PRIVATE_CHAIN)
static __attribute__((__noinline__)) long v_ops_private(long unused,long value)
#ifdef V_OPS_SELECTED_SOURCE
{ return value + unused + ORIGINAL_STEP; }
#else
{ return value + ORIGINAL_STEP; }
#endif
STEP_BODY long v_ops_step(long value) { return v_ops_private(value+100,value); }
#else
STEP_BODY long v_ops_step(long value) { return value + ORIGINAL_STEP; }
#endif
BODY long v_ops_other(long value) { return value + ORIGINAL_OTHER; }
BODY long v_ops_step_v1(long value) { return value + 330; }
BODY long v_ops_other_v1(long value) { return value + 440; }
BODY long v_ops_step_v2(long value) { return value + 3330; }
BODY long v_ops_other_v2(long value) { return value + 4440; }
#ifdef V_OPS_DYNAMIC_HOLDER
#ifdef V_OPS_DEFERRED_HOLDER
static BODY void v_ops_work(struct work_struct *work)
{
 struct v_operations *out = container_of(to_delayed_work(work), struct v_operations, work);
 out->work_result = 7 + ORIGINAL_STEP;
 complete(&out->work_done);
}
static BODY void v_ops_timer(struct timer_list *timer)
{
 struct v_operations *out = container_of(timer, struct v_operations, timer);
 out->timer_result = 9 + ORIGINAL_OTHER;
 complete(&out->timer_done);
}
#endif
#ifdef V_OPS_CALLBACK_ALIASES
#define CALLBACK_ALIAS(name) extern __typeof__(name) name##_alias __attribute__((alias(#name)))
CALLBACK_ALIAS(v_ops_step);
CALLBACK_ALIAS(v_ops_other);
#ifdef V_OPS_DEFERRED_HOLDER
CALLBACK_ALIAS(v_ops_work);
CALLBACK_ALIAS(v_ops_timer);
/* Keep an alias chain in the original Source address operand. */
extern __typeof__(v_ops_work) v_ops_work_alias_chain __attribute__((alias("v_ops_work_alias")));
#define STORED_WORK v_ops_work_alias_chain
#endif
#define STORED_CALLBACK(name) name##_alias
#else
#define STORED_CALLBACK(name) name
#define STORED_WORK v_ops_work
#endif
#ifdef V_OPS_ENTRY_NAMES
void v_ops_initialize(struct v_operations *out) __asm__("v_ops_native_initialize");
__attribute__((__noinline__,optnone)) __visible void v_ops_native_initialize_peer(struct v_operations *out)
{out->step=v_ops_step;out->other=v_ops_other;}
#endif
#if defined(V_OPS_INITIALIZER_TABLE) || defined(V_OPS_SYSCALL_HOLDER)
#define INITIALIZER __attribute__((__noinline__,optnone,no_instrument_function)) __visible
#else
#define INITIALIZER __attribute__((__noinline__,optnone)) __visible
#endif
#ifdef V_OPS_PATCHABLE_HOLDER
__attribute__((__noinline__,optnone)) __visible void v_ops_assign(struct v_operations *out)
#else
INITIALIZER void v_ops_initialize(struct v_operations *out)
#endif
{
 out->step=STORED_CALLBACK(v_ops_step);out->other=STORED_CALLBACK(v_ops_other);
#ifdef V_OPS_DEFERRED_HOLDER
 INIT_DELAYED_WORK(&out->work, STORED_WORK);
 timer_setup(&out->timer, STORED_CALLBACK(v_ops_timer), 0);
#endif
}
#ifdef V_OPS_PATCHABLE_HOLDER
INITIALIZER void v_ops_initialize(struct v_operations *out) {v_ops_assign(out);}
static unsigned long native_assignment;
#endif
#ifdef V_OPS_INITIALIZER_TABLE
struct initializer_operations {void (*initialize)(struct v_operations *);};
static const struct initializer_operations v_ops_initializers = {.initialize=v_ops_initialize};
BTF_ID_LIST_SINGLE(v_initializer_type, struct, initializer_operations)
static u32 live_initializer_type;
#ifdef V_OPS_INITIALIZER_DIRECT
#include <asm/pgtable_types.h>
static unsigned long native_initializer;
#endif
#endif
#endif
#ifdef V_OPS_STORAGE_NAMES
#define TABLE_NAME __asm__("v_ops_native_callbacks")
#else
#define TABLE_NAME
#endif
#ifdef V_OPS_MUTABLE_TABLE
#define TABLE_CONST
#else
#define TABLE_CONST const
#endif
#ifdef V_OPS_NULL_METHODS
#define ORIGINAL_PAIR {0,0}
#else
#define ORIGINAL_PAIR {v_ops_step,v_ops_other}
#endif
#ifdef V_OPS_FLEXIBLE_TABLE
struct callback_holder {
 unsigned long tag;
#ifdef V_OPS_ZERO_LENGTH_VIEW
 union {
  struct v_operations methods[2];
  struct v_operations zero[0];
 };
#else
 struct v_operations methods[
#ifndef V_OPS_FLEXIBLE_SOURCE
  2
#endif
 ];
#endif
};
static TABLE_CONST struct callback_holder v_ops_callbacks TABLE_NAME = {
 .tag=11,.methods={ORIGINAL_PAIR,ORIGINAL_PAIR}
};
#define ORIGINAL_METHODS (&v_ops_callbacks.methods[1])
#elif defined(V_OPS_NESTED_TABLE)
struct callback_holder {
 unsigned long tag;
#ifdef V_OPS_UNION_TABLE
 union {
  struct {void (*step)(void);void (*other)(void);} a_incompatible[2];
  struct v_operations aliases[2], methods[2];
  struct {void (*step)(void);void (*other)(void);} z_incompatible[2];
  unsigned long words[4];
 };
#else
 struct v_operations methods[2];
#endif
};
#ifdef V_OPS_INTEGER_INITIALIZER
#define HOLDER_METHODS .words={(unsigned long)v_ops_step,(unsigned long)v_ops_other, \
                              (unsigned long)v_ops_step,(unsigned long)v_ops_other}
#else
#define HOLDER_METHODS .methods={ORIGINAL_PAIR,ORIGINAL_PAIR}
#endif
static TABLE_CONST struct callback_holder v_ops_callbacks[2] TABLE_NAME = {
 {.tag=11,HOLDER_METHODS},
 {.tag=22,HOLDER_METHODS}
};
#define ORIGINAL_METHODS (&v_ops_callbacks[1].methods[1])
#else
static TABLE_CONST struct v_operations v_ops_callbacks TABLE_NAME = {.step=v_ops_step,.other=v_ops_other};
#define ORIGINAL_METHODS (&v_ops_callbacks)
#endif
BTF_ID_LIST_SINGLE(v_ops_type, struct, v_operations)
static u32 live_type;
struct object {
#ifdef V_OPS_NATIVE_RETURN
 v_returned_method returned;
#endif
#if defined(V_OPS_NO_OWNER)
#elif defined(V_OPS_RESERVE)
 struct ebpfos_operations_owner *owner;
#else
 struct ebpfos_operations *lease;
#endif
 const struct v_operations *methods;
#ifdef V_OPS_DYNAMIC_HOLDER
 struct v_operations local_methods;
#endif
};
#ifdef V_OPS_SYSCALL_HOLDER
/* A diagnostic Source syscall root initializes a fresh Native object through
 * its original constructor. The original callback stores carry the version. */
__attribute__((__noinline__,optnone)) __visible
long __x64_sys_getpgid(const struct pt_regs *regs)
{
 struct fd handle = fdget(regs->di);
 struct object *object;
 if (!fd_file(handle)) return -EBADF;
 object = fd_file(handle)->private_data;
 v_ops_initialize(&object->local_methods);
 fdput(handle);
 return 0;
}
#endif
static int fixture_open(struct inode *inode, struct file *file)
{
 struct object *object = kzalloc(sizeof(*object), GFP_KERNEL);
 if (!object) return -ENOMEM;
#if defined(V_OPS_DYNAMIC_HOLDER)
#ifdef V_OPS_DEFERRED_HOLDER
 init_completion(&object->local_methods.work_done);
 init_completion(&object->local_methods.timer_done);
#endif
#ifdef V_OPS_INITIALIZER_TABLE
#ifdef V_OPS_INITIALIZER_DIRECT
 READ_ONCE(v_ops_initializers.initialize)(&object->local_methods);
#else
 {
  struct ebpfos_operations *initializer = ebpfos_operations_current(&v_ops_initializers,
   live_initializer_type, sizeof(v_ops_initializers), THIS_MODULE);
  const struct initializer_operations *methods;
  if (IS_ERR(initializer)) {kfree(object);return PTR_ERR(initializer);}
  methods = initializer ? ebpfos_operations_table(initializer) : &v_ops_initializers;
  READ_ONCE(methods->initialize)(&object->local_methods);
  ebpfos_operations_put(initializer);
 }
#endif
#else
#ifdef V_OPS_ENTRY_NAMES
 if (file->f_flags & O_APPEND) v_ops_native_initialize_peer(&object->local_methods);
 else
#endif
 v_ops_initialize(&object->local_methods);
#endif
 object->methods=&object->local_methods;
#elif defined(V_OPS_NO_OWNER)
 object->methods = ORIGINAL_METHODS;
#elif defined(V_OPS_RESERVE)
 object->owner = ebpfos_operations_reserve(live_type, GFP_KERNEL);
 if (IS_ERR(object->owner)) {int error=PTR_ERR(object->owner);kfree(object);return error;}
 object->methods = ebpfos_operations_resolve(object->owner, ORIGINAL_METHODS);
#else
 object->lease = ebpfos_operations_current(ORIGINAL_METHODS, live_type, sizeof(v_ops_callbacks), THIS_MODULE);
 if (IS_ERR(object->lease)) {int error=PTR_ERR(object->lease);kfree(object);return error;}
 object->methods = object->lease ? ebpfos_operations_table(object->lease) : ORIGINAL_METHODS;
#endif
 file->private_data = object;return 0;
}
static int fixture_release(struct inode *inode, struct file *file)
{
 struct object *object = file->private_data;
#ifdef V_OPS_DEFERRED_HOLDER
 cancel_delayed_work_sync(&object->local_methods.work);
 timer_shutdown_sync(&object->local_methods.timer);
#endif
#if defined(V_OPS_NO_OWNER)
#elif defined(V_OPS_RESERVE)
 ebpfos_operations_owner_put(object->owner);
#else
 ebpfos_operations_put(object->lease);
#endif
 kfree(object);return 0;
}
BODY loff_t v_ops_seek(struct file *file, loff_t offset, int whence) { return offset + 10; }
BODY loff_t v_ops_seek_v1(struct file *file, loff_t offset, int whence)
{
 if (READ_ONCE(hold)) {
  atomic_set(&ready, 1);while (READ_ONCE(hold)) msleep(10);atomic_set(&ready, 0);
 }
 return offset + 110;
}
BODY loff_t v_ops_seek_v2(struct file *file, loff_t offset, int whence) { return offset + 1110; }
#ifdef V_OPS_STORAGE_SECTION
extern long v_storage_left(long value),v_storage_right(long value);
#endif
#ifdef V_OPS_LINUX_WORK
static long v_linux_work(void *arg) {return *(long *)arg+17;}
struct v_linux_work_operations {
 long (*run)(int cpu,long (*fn)(void *),void *arg,struct lock_class_key *key);
};
static const struct v_linux_work_operations v_linux_work_factory
 __attribute__((used,section(".linux_work_factory")))={.run=work_on_cpu_key};
#endif
static long command(struct file *file, unsigned int number, long tag)
{
 struct object *object = file->private_data;
#ifdef V_OPS_NATIVE_RETURN
 if(number==0x419) {object->returned=v_ops_make_callback();return object->returned(7);}
 if(number==0x41a)return (long)object->returned;
 if(number==0x41b)return object->returned?object->returned(7):-ENOENT;
#endif
#ifdef V_OPS_PRIVATE_STEP
 if (number == 0x402) return object->methods == ORIGINAL_METHODS;
#endif
#ifdef V_OPS_FUNCTION_VIEW_TEST
 if (number == 0x402) return object->methods == ORIGINAL_METHODS;
 if (number == 0x403) return !!ebpfos_ptview_entry((unsigned long)v_ops_step);
 if (number == 0x413) return !!((ebpfos_ptview_leaf(current->mm, (unsigned long)v_ops_step) ^
  ebpfos_ptview_leaf(NULL, (unsigned long)v_ops_step)) & PTE_PFN_MASK);
 if (number == 0x415) return v_ops_step(7);
 if (number == 0x41c) return !!((ebpfos_ptview_leaf(current->mm, (unsigned long)object->methods) ^
  ebpfos_ptview_leaf(NULL, (unsigned long)object->methods)) & PTE_PFN_MASK);
 if (number == 0x414) {
  u8 bytes[sizeof(native_function_entry)];
  int error = ebpfos_ptview_read_native(bytes, (void *)ebpfos_ptview_entry((unsigned long)v_ops_step), sizeof(bytes));
  return error ? error : !memcmp(bytes, native_function_entry, sizeof(bytes));
 }
#endif
#ifdef V_OPS_LINUX_WORK
 if (number == 0x412) {
  long value=7;
  return READ_ONCE(v_linux_work_factory.run)(raw_smp_processor_id(),v_linux_work,&value,NULL);
 }
#endif
#ifdef V_OPS_STORAGE_SECTION
 if (number == 0x410) return v_storage_left(7);
 if (number == 0x411) return v_storage_right(7);
#endif
#ifdef V_OPS_DEFERRED_HOLDER
 if (number == 0x40b) return (long)object->local_methods.work.work.func;
 if (number == 0x40c) return (long)object->local_methods.timer.function;
 if (number == 0x408) {
  schedule_delayed_work(&object->local_methods.work, 60 * HZ);
  mod_timer(&object->local_methods.timer, jiffies + 60 * HZ);
  return 0;
 }
 if (number == 0x409) {
  flush_delayed_work(&object->local_methods.work);
  if (!wait_for_completion_timeout(&object->local_methods.work_done, 5 * HZ)) return -ETIMEDOUT;
  return object->local_methods.work_result;
 }
 if (number == 0x40a) {
  mod_timer(&object->local_methods.timer, jiffies + 1);
  if (!wait_for_completion_timeout(&object->local_methods.timer_done, 5 * HZ)) return -ETIMEDOUT;
  return object->local_methods.timer_result;
 }
#endif
#ifdef V_OPS_NO_ENTRY
#ifdef V_OPS_DYNAMIC_HOLDER
 if (number == 0x402) return object->methods == &object->local_methods;
#ifdef V_OPS_PATCHABLE_HOLDER
 if (number == 0x40f) return !!ebpfos_ptview_entry(native_assignment) &&
  !((ebpfos_ptview_leaf(current->mm,native_assignment) ^
     ebpfos_ptview_leaf(NULL,native_assignment)) & PTE_PFN_MASK);
#endif
#ifdef V_OPS_INITIALIZER_DIRECT
 if (number == 0x40d) return !((ebpfos_ptview_leaf(current->mm, native_initializer) ^
  ebpfos_ptview_leaf(NULL, native_initializer)) & PTE_PFN_MASK);
 if (number == 0x40e) return !!((ebpfos_ptview_leaf(current->mm, (unsigned long)&v_ops_initializers) ^
  ebpfos_ptview_leaf(NULL, (unsigned long)&v_ops_initializers)) & PTE_PFN_MASK);
#endif
#ifdef V_OPS_INITIALIZER_TABLE
 if (number == 0x404) return !!ebpfos_ptview_entry((unsigned long)READ_ONCE(v_ops_initializers.initialize));
#else
 if (number == 0x404) return !!ebpfos_ptview_entry((unsigned long)v_ops_initialize);
#endif
#ifdef V_OPS_ENTRY_NAMES
 if (number == 0x405) return !!ebpfos_ptview_entry((unsigned long)v_ops_native_initialize_peer);
#endif
#else
 if (number == 0x402) return object->methods == ORIGINAL_METHODS;
#endif
 if (number == 0x403) return ebpfos_ptview_entry((unsigned long)v_ops_step);
 if (number == 0x407) {
  unsigned long value;
  return ebpfos_ptview_read_native(&value, (void *)-PAGE_SIZE, sizeof(value));
 }
#endif
#ifdef V_OPS_NULL_METHODS
 if (number == 0x406) return !!object->methods->step | (!!object->methods->other << 1);
 if (number == STEP) return object->methods->step ? object->methods->step(7) : 37;
 if (number == OTHER) return object->methods->other ? object->methods->other(9) : 49;
#else
 if (number == STEP) return object->methods->step(7);
 if (number == OTHER) return object->methods->other(9);
#endif
 return number + tag;
}
BODY long v_ops_ioctl(struct file *file, unsigned int number, unsigned long argument) { return command(file, number, 20); }
BODY long v_ops_ioctl_v1(struct file *file, unsigned int number, unsigned long argument) { return command(file, number, 220); }
BODY long v_ops_ioctl_v2(struct file *file, unsigned int number, unsigned long argument) { return command(file, number, 2220); }
BODY long v_ops_bad(void) { return 0; }
static const struct file_operations v_ops_files = {
 .owner=THIS_MODULE,.open=fixture_open,.release=fixture_release,
 .llseek=v_ops_seek,.unlocked_ioctl=v_ops_ioctl,
};
#ifndef V_OPS_DEVICE
#define V_OPS_DEVICE "v-operations"
#endif
static struct miscdevice device = {.minor=MISC_DYNAMIC_MINOR,.name=V_OPS_DEVICE,.fops=&v_ops_files};
static int ready_get(char *buffer, const struct kernel_param *unused)
{ return scnprintf(buffer, PAGE_SIZE, "%d\n", atomic_read(&ready)); }
static const struct kernel_param_ops ready_ops = {.get=ready_get};
module_param_cb(ready, &ready_ops, NULL, 0400);
#ifdef V_OPS_SHARED_TEXT_TEST
static int shared_text_check(void)
{
 __typeof__(&ftrace_text_reserve) reserve = (void *)ebpfos_ptview_symbol("ftrace_text_reserve");
 __typeof__(&ftrace_text_release) release = (void *)ebpfos_ptview_symbol("ftrace_text_release");
 const char *names[] = {"work_on_cpu_key", "work_for_cpu_fn"};
 struct ftrace_text_reservation *a = NULL, *b = NULL, *writer;
 unsigned long ips[ARRAY_SIZE(names)];
 u8 before[ARRAY_SIZE(names)][MCOUNT_INSN_SIZE], after[MCOUNT_INSN_SIZE];
 unsigned int i;
 int error = -ENOENT;
 if (!reserve || !release) return error;
 for (i = 0; i < ARRAY_SIZE(names); ++i) {
  unsigned long address = ebpfos_ptview_symbol(names[i]);
  ips[i] = address ? ebpfos_ptview_entry(address) : 0;
  if (!ips[i]) return -ENOENT;
  error = ebpfos_ptview_read_native(before[i], (void *)ips[i], sizeof(before[i]));
  if (error) return error;
 }
 a = reserve(ips, ARRAY_SIZE(ips), true);
 if (IS_ERR(a)) return PTR_ERR(a);
 b = reserve(ips + 1, ARRAY_SIZE(ips) - 1, true);
 if (IS_ERR(b)) {error = PTR_ERR(b);b = NULL;goto out;}
 writer = reserve(ips, ARRAY_SIZE(ips), false);
 if (!IS_ERR(writer)) {release(writer);error = -EUCLEAN;goto out;}
 if (PTR_ERR(writer) != -EBUSY) {error = PTR_ERR(writer);goto out;}
 release(a);a = NULL;
 writer = reserve(ips, ARRAY_SIZE(ips), false);
 if (!IS_ERR(writer)) {release(writer);error = -EUCLEAN;goto out;}
 if (PTR_ERR(writer) != -EBUSY) {error = PTR_ERR(writer);goto out;}
 {
  struct kprobe probe = {.addr = (void *)ips[1]};
  error = register_kprobe(&probe);
  if (!error) {unregister_kprobe(&probe);error = -EUCLEAN;goto out;}
  if (error != -EBUSY) goto out;
 }
 release(b);b = NULL;
 writer = reserve(ips, ARRAY_SIZE(ips), false);
 if (IS_ERR(writer)) {error = PTR_ERR(writer);goto out;}
 release(writer);
 for (i = 0; i < ARRAY_SIZE(ips); ++i) {
  error = ebpfos_ptview_read_native(after, (void *)ips[i], sizeof(after));
  if (error) goto out;
  if (memcmp(before[i], after, sizeof(after))) {error = -EUCLEAN;goto out;}
 }
 error = 0;
out:
 release(b);release(a);return error;
}
#endif
#ifdef V_OPS_TEXT_UPDATE_TEST
/* Ordinary stock ftrace entries: no reserved entries or extra padding. */
__attribute__((__noinline__,optnone)) __visible long text_update_first(long x) { return x + 3; }
__attribute__((__noinline__,optnone)) __visible long text_update_neighbor(long x) { return x + 7; }
__attribute__((__noinline__,optnone)) __visible long text_update_target(long x) { return x + 300; }
static const unsigned long text_update_cookie = 11;
static int text_update_check(void)
{
 __typeof__(&ftrace_text_reserve) reserve = (void *)ebpfos_ptview_symbol("ftrace_text_reserve");
 __typeof__(&ftrace_text_release) release = (void *)ebpfos_ptview_symbol("ftrace_text_release");
 __typeof__(&smp_text_poke_transaction) transaction = (void *)ebpfos_ptview_symbol("smp_text_poke_transaction");
 __typeof__(&text_poke_copy_locked) copy = (void *)ebpfos_ptview_symbol("text_poke_copy_locked");
 __typeof__(&text_poke_set) fill = (void *)ebpfos_ptview_symbol("text_poke_set");
 __typeof__(&ebpfos_ptview_compose) compose = (void *)ebpfos_ptview_symbol("ebpfos_ptview_compose");
 struct mutex *text_lock = (void *)ebpfos_ptview_symbol("text_mutex");
 struct ebpfos_ptview *views[2] = {}, *combined = NULL;
 struct ftrace_text_reservation *reader = NULL, *writer = NULL;
 unsigned long first = ebpfos_ptview_entry((unsigned long)text_update_first);
 unsigned long neighbor = ebpfos_ptview_entry((unsigned long)text_update_neighbor);
 unsigned long selected_cookie = 22;
 u8 selected[5], original[5];
 struct text_poke_pair forward = {.addr = (void *)neighbor}, reverse;
 struct ebpfos_ptview_change change;
 bool changed = false, bad_fill = false;
 int error = -EINVAL, restored;
 if (!reserve || !release || !transaction || !copy || !fill || !compose || !text_lock || !first || !neighbor ||
     (first & PAGE_MASK) != (neighbor & PAGE_MASK)) return -EINVAL;
 if (!entry_native_jump(first, (unsigned long)text_update_target, selected) ||
     !entry_native_jump(neighbor, (unsigned long)text_update_target, forward.after)) return -ERANGE;
 error = ebpfos_ptview_read_native(original, (void *)first, sizeof(original));
 if (error) return error;
 error = ebpfos_ptview_read_native(forward.before, (void *)neighbor, sizeof(forward.before));
 if (error) return error;
 reverse.addr = forward.addr;memcpy(reverse.before, forward.after, 5);memcpy(reverse.after, forward.before, 5);
 reader = reserve(&first, 1, true);
 if (IS_ERR(reader)) return PTR_ERR(reader);
 writer = reserve(&neighbor, 1, false);
 if (IS_ERR(writer)) {error = PTR_ERR(writer);writer = NULL;goto out;}
 change = (struct ebpfos_ptview_change){first, selected, sizeof(selected)};
 views[0] = ebpfos_ptview_prepare(&change, 1, THIS_MODULE);
 if (IS_ERR(views[0])) {error = PTR_ERR(views[0]);views[0] = NULL;goto out;}
 change = (struct ebpfos_ptview_change){(unsigned long)&text_update_cookie, &selected_cookie, sizeof(selected_cookie)};
 views[1] = ebpfos_ptview_prepare(&change, 1, THIS_MODULE);
 if (IS_ERR(views[1])) {error = PTR_ERR(views[1]);views[1] = NULL;goto out;}
 combined = compose(views, ARRAY_SIZE(views));
 if (IS_ERR(combined)) {error = PTR_ERR(combined);combined = NULL;goto out;}
 error = ebpfos_ptview_bind(combined);
 if (error) goto out;
 if (text_update_first(1) != 301 || text_update_neighbor(1) != 8 || READ_ONCE(text_update_cookie) != 22) {error = -EUCLEAN;goto out;}
 mutex_lock(text_lock);
 error = transaction(&forward, 1);
 if (!error) changed = true;
 mutex_unlock(text_lock);
 /* No concurrent callers of these diagnostic functions: the stock copy/set
  * primitives require quiescent text. Restore before calling the neighbor. */
 if (!error) {
  unsigned int i;
  fill((void *)neighbor, 0xcc, 5);
  for (i = 0; i < 5; ++i) if (READ_ONCE(((u8 *)neighbor)[i]) != 0xcc) bad_fill = true;
  mutex_lock(text_lock);
  copy((void *)neighbor, forward.after, sizeof(forward.after), false);
  copy((void *)first, original, sizeof(original), false);
  mutex_unlock(text_lock);
 }
 if (error) goto out;
 if (bad_fill || text_update_first(1) != 301 || text_update_neighbor(1) != 301 ||
     memcmp((void *)first, selected, 5) || memcmp((void *)neighbor, forward.after, 5)) {error = -EUCLEAN;goto out;}
 error = ebpfos_ptview_bind(NULL);
 if (error) goto out;
 if (text_update_first(1) != 4 || text_update_neighbor(1) != 301 || READ_ONCE(text_update_cookie) != 11) {error = -EUCLEAN;goto out;}
 /* The separately prepared input receives updates too. */
 error = ebpfos_ptview_bind(views[0]);
 if (error) goto out;
 if (text_update_first(1) != 301 || text_update_neighbor(1) != 301) {error = -EUCLEAN;goto out;}
 mutex_lock(text_lock);error = transaction(&reverse, 1);mutex_unlock(text_lock);
 if (error) goto out;
 changed = false;
 if (text_update_first(1) != 301 || text_update_neighbor(1) != 8) error = -EUCLEAN;
out:
 restored = ebpfos_ptview_bind(NULL);
 if (!error) error = restored;
 if (changed) {mutex_lock(text_lock);restored = transaction(&reverse, 1);mutex_unlock(text_lock);if (!error) error = restored;}
 ebpfos_ptview_put(combined);ebpfos_ptview_put(views[1]);ebpfos_ptview_put(views[0]);
 release(writer);release(reader);
 return error;
}
#endif
static int __init start(void)
{
#ifdef V_OPS_FUNCTION_VIEW_TEST
 int entry_error = ebpfos_ptview_read_native(native_function_entry,
  (void *)ebpfos_ptview_entry((unsigned long)v_ops_step), sizeof(native_function_entry));
 if (entry_error) return entry_error;
#endif
#ifdef V_OPS_TEXT_UPDATE_TEST
 int text_error = text_update_check();
 if (text_error) {pr_err("view text updates failed: %d\n", text_error);return text_error;}
 pr_info("view text updates passed\n");
#endif
#ifdef V_OPS_SHARED_TEXT_TEST
 int error = shared_text_check();
 if (error) {pr_err("shared text ownership failed: %d\n", error);return error;}
 pr_info("shared text ownership passed\n");
#endif
#ifdef V_OPS_INITIALIZER_TABLE
#ifdef V_OPS_PATCHABLE_HOLDER
 native_assignment = ebpfos_ptview_symbol("v_ops_assign");
 if (!native_assignment) return -ENOENT;
#endif
#ifdef V_OPS_INITIALIZER_DIRECT
 native_initializer = (unsigned long)READ_ONCE(v_ops_initializers.initialize);
#endif
 live_initializer_type = btf_module_type_id(THIS_MODULE, v_initializer_type[0]);
 if (!live_initializer_type) return -ENOENT;
#endif
 live_type = btf_module_type_id(THIS_MODULE, v_ops_type[0]);return live_type ? misc_register(&device) : -ENOENT;
}
static void __exit finish(void) { misc_deregister(&device); }
module_init(start);module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("BTF-generated operations map and object lifetime controls");
