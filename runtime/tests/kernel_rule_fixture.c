// SPDX-License-Identifier: GPL-2.0-only
/* A focused owner with an existing operation mutex and a real NET_RX NAPI
 * callback. This does not install quiescence hooks into arbitrary objects. */
#include <linux/bpf_operations.h>
#include <linux/ebpfos_operations.h>
#include <linux/ebpfos_rule_cache.h>
#include <linux/ebpfos_task_rule.h>
#include <linux/btf_ids.h>
#include <linux/completion.h>
#include <linux/delay.h>
#include <linux/etherdevice.h>
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/perf_event.h>
#include <linux/slab.h>
#include <linux/uaccess.h>
#include <net/net_namespace.h>
#include <asm/ptrace.h>
#include "kernel_rule_fixture.h"
#define BODY __attribute__((__noinline__,optnone)) __visible
struct l6_object;
struct l6_methods { long (*step)(struct l6_object *, long); int (*poll)(struct napi_struct *, int); };
struct l6_object {
 struct mutex lock;
 const struct l6_methods *methods;
 struct ebpfos_rule_cache cache;
 struct ebpfos_rule_decision *queued, *poll_decision;
 struct ebpfos_operations *async_operations;
 struct napi_struct napi;
 struct completion done;
 u64 identity;
 long async_result;
 bool prepared;
};
static struct net_device *network;
static atomic64_t object_ids = ATOMIC64_INIT(0);
static u32 methods_type;
static int task_hold;
static atomic_t task_ready = ATOMIC_INIT(0);
module_param(task_hold, int, 0600);
static int task_ready_get(char *buffer, const struct kernel_param *unused)
{ return scnprintf(buffer, PAGE_SIZE, "%d\n", atomic_read(&task_ready)); }
static const struct kernel_param_ops task_ready_ops = {.get=task_ready_get};
module_param_cb(task_ready, &task_ready_ops, NULL, 0400);
long l6_step_original(struct l6_object *, long);
long l6_step_canary(struct l6_object *, long);
long l6_step_next(struct l6_object *, long);
long l6_task_canary(const struct pt_regs *);
int l6_poll_original(struct napi_struct *, int);
int l6_poll_canary(struct napi_struct *, int);
int l6_poll_next(struct napi_struct *, int);
static int complete_poll(struct napi_struct *napi, int value)
{
 struct l6_object *object = container_of(napi, struct l6_object, napi);
 object->async_result = in_serving_softirq() ? value : -EUCLEAN;
 napi_complete_done(napi, 0);complete(&object->done);return 0;
}
BODY long l6_step_original(struct l6_object *object, long value) { return value + 10; }
BODY long l6_step_canary(struct l6_object *object, long value) { return value + 110; }
BODY long l6_step_next(struct l6_object *object, long value) { return value + 210; }
BODY long l6_task_canary(const struct pt_regs *regs)
{
 if (READ_ONCE(task_hold)) {
  atomic_set(&task_ready, 1);
  while (READ_ONCE(task_hold)) msleep(10);
  atomic_set(&task_ready, 0);
 }
 return 100001;
}
BODY int l6_poll_original(struct napi_struct *napi, int budget) { return complete_poll(napi, 10); }
BODY int l6_poll_canary(struct napi_struct *napi, int budget) { return complete_poll(napi, 110); }
BODY int l6_poll_next(struct napi_struct *napi, int budget) { return complete_poll(napi, 210); }
static const struct l6_methods l6_original = {.step=l6_step_original,.poll=l6_poll_original};
static const struct l6_methods l6_other_original = {.step=l6_step_original,.poll=l6_poll_original};
static int orphan_poll(struct napi_struct *napi, int budget)
{
 struct l6_object *object = container_of(napi, struct l6_object, napi);
 struct bpf_kernel_rule_ctx context;
 const struct l6_methods *methods;
 ebpfos_rule_context(&context, object->identity, L6_ASYNC);
 context.netns = dev_net(napi->dev)->ns.inum;
 object->queued = ebpfos_rule_resolve(&context, GFP_ATOMIC);
 if (IS_ERR(object->queued)) {object->queued = NULL;return complete_poll(napi, -ENOMEM);}
 object->async_operations = ebpfos_rule_operations(object->queued, &l6_original, methods_type, sizeof(l6_original));
 methods = object->async_operations ? ebpfos_operations_table(object->async_operations) : &l6_original;
 object->poll_decision = ebpfos_rule_decision_get(object->queued);
 napi->poll = methods->poll;return napi->poll(napi, budget);
}
/* The typed table resolver below runs only on first use. */
static long unresolved_step(struct l6_object *object, long value)
{
 int error;
 ebpfos_rule_context(&object->cache.context, object->identity, L6_STEP);
 error = ebpfos_rule_cache_resolve(&object->cache, ebpfos_task_rule_decision(), GFP_KERNEL);
 return error ? error : object->methods->step(object, value);
}
static const struct l6_methods l6_resolver = {.step=unresolved_step,.poll=l6_poll_original};
BTF_ID_LIST_SINGLE(l6_methods_btf, struct, l6_methods)
static int open_object(struct inode *inode, struct file *file)
{
 struct bpf_kernel_rule_ctx context;
 struct l6_object *object = kzalloc(sizeof(*object), GFP_KERNEL);
 if (!object) return -ENOMEM;
 mutex_init(&object->lock);init_completion(&object->done);
 object->identity = atomic64_inc_return(&object_ids);
 ebpfos_rule_context(&context, object->identity, L6_STEP);
 ebpfos_rule_cache_init(&object->cache, (void **)&object->methods,
  (file->f_flags & O_APPEND) ? &l6_other_original : &l6_original,
  &l6_resolver, methods_type, sizeof(l6_original), &context);
 netif_napi_add(network, &object->napi, l6_poll_original);napi_enable(&object->napi);
 file->private_data = object;return 0;
}
static int close_object(struct inode *inode, struct file *file)
{
 struct l6_object *object = file->private_data;
 napi_disable(&object->napi);netif_napi_del(&object->napi);
 ebpfos_rule_decision_put(object->queued);ebpfos_rule_decision_put(object->poll_decision);
 ebpfos_rule_cache_destroy(&object->cache);
 kfree(object);return 0;
}
/* Both timings call the SAME compiled indirect-call loop, with the same
 * target body. Resolution, mutex and copy_to_user are outside the interval. */
BODY static u64 timed(const struct l6_methods **slot, struct l6_object *object, unsigned long iterations, u64 *result)
{
 u64 start = ktime_get_ns(), sum = 0;
 unsigned long i;
 for (i = 0; i < iterations; ++i) sum += (*slot)->step(object, i);
 *result = sum;return ktime_get_ns() - start;
}
struct cost_sample { u64 ns, cycles, instructions, enabled, running, result; };
static struct cost_sample sample_cost(struct l6_object *object, u64 iterations,
 struct perf_event *cycles, struct perf_event *instructions)
{
 struct cost_sample sample;
 u64 c0, c1, i0, i1, en0, en1, run0, run1, ignored_en, ignored_run;
 unsigned long flags;
 c0 = perf_event_read_value(cycles, &en0, &run0);
 i0 = perf_event_read_value(instructions, &ignored_en, &ignored_run);
 /* Measurement control only: neither branch changes the called body.
  * Record hardware counts as well as wall time. */
 preempt_disable();local_irq_save(flags);
 sample.ns = timed(&object->methods, object, iterations, &sample.result);
 local_irq_restore(flags);preempt_enable();
 i1 = perf_event_read_value(instructions, &ignored_en, &ignored_run);
 c1 = perf_event_read_value(cycles, &en1, &run1);
 sample.cycles = c1 - c0;sample.instructions = i1 - i0;
 sample.enabled = en1 - en0;sample.running = run1 - run0;return sample;
}
static int measure_cost(struct l6_object *object, void __user *output)
{
 struct perf_event_attr attr = {.type=PERF_TYPE_HARDWARE,.size=sizeof(attr),
  .config=PERF_COUNT_HW_CPU_CYCLES,.disabled=1,.pinned=1,.exclude_user=1,.exclude_hv=1};
 struct perf_event *cycles, *instructions;
 struct l6_cost cost;
 struct cost_sample native, cached;
 const struct l6_methods *selected;
 int error;
 if (copy_from_user(&cost, output, sizeof(cost))) return -EFAULT;
 if (!cost.iterations || cost.iterations > 100000) return -EINVAL;
 error = object->methods->step(object, 7);
 if (error < 0) return error;
 cycles = perf_event_create_kernel_counter(&attr, -1, current, NULL, NULL);
 if (IS_ERR(cycles)) return PTR_ERR(cycles);
 attr.config = PERF_COUNT_HW_INSTRUCTIONS;
 instructions = perf_event_create_kernel_counter(&attr, -1, current, NULL, NULL);
 if (IS_ERR(instructions)) {error = PTR_ERR(instructions);goto release_cycles;}
 selected = object->methods;
 cost.bound_fields = object->cache.operations ? ebpfos_operations_bound(object->cache.operations) : 0;
 perf_event_enable(cycles);perf_event_enable(instructions);
 /* Native publication and rule publication use the SAME object field,
  * loop, code address and data placement. Alternate which runs first. */
 if (cost.order & 1) cached = sample_cost(object, cost.iterations, cycles, instructions);
 object->methods = &l6_original;
 native = sample_cost(object, cost.iterations, cycles, instructions);
 object->methods = selected;
 if (!(cost.order & 1)) cached = sample_cost(object, cost.iterations, cycles, instructions);
 perf_event_disable(instructions);perf_event_disable(cycles);
 cost.native_ns = native.ns;cost.cached_ns = cached.ns;cost.result = cached.result;
 cost.native_cycles = native.cycles;cost.cached_cycles = cached.cycles;
 cost.native_instructions = native.instructions;cost.cached_instructions = cached.instructions;
 cost.native_enabled = native.enabled;cost.native_running = native.running;
 cost.cached_enabled = cached.enabled;cost.cached_running = cached.running;
 error = copy_to_user(output, &cost, sizeof(cost)) ? -EFAULT : 0;
 perf_event_release_kernel(instructions);
release_cycles:
 perf_event_release_kernel(cycles);return error;
}
static long command(struct file *file, unsigned int number, unsigned long argument)
{
 struct l6_object *object = file->private_data;
 long result = 0;
 mutex_lock(&object->lock);
 if (number == L6_ID) {result = object->identity;goto out;}
 if (number == L6_QUIESCENT) {
  if (object->prepared) {result = -EBUSY;goto out;}
  /* The registered NAPI pointer needs a lease until it is rearmed too. */
  object->napi.poll = orphan_poll;
  ebpfos_rule_decision_put(object->poll_decision);object->poll_decision = NULL;
  ebpfos_rule_cache_quiescent(&object->cache);goto out;
 }
 switch (number) {
 case L6_STEP: result = object->methods->step(object, 7);break;
 case L6_CURRENT: {
  struct ebpfos_operations *operations = ebpfos_operations_current(&l6_original,
   methods_type, sizeof(l6_original), THIS_MODULE);
  const struct l6_methods *methods = operations ? ebpfos_operations_table(operations) : &l6_original;
  result = methods->step(object, 7);ebpfos_operations_put(operations);break;
 }
 case L6_RESERVED: {
  struct ebpfos_operations_owner *owner = ebpfos_operations_reserve(methods_type, GFP_KERNEL);
  const struct l6_methods *methods;
  if (IS_ERR(owner)) {result = PTR_ERR(owner);break;}
  methods = ebpfos_operations_resolve(owner, &l6_original);
  result = methods->step(object, 7);ebpfos_operations_owner_put(owner);break;
 }
 case L6_INNER: {
  struct ebpfos_rule_cache inner_cache;
  const struct l6_methods *inner;
  struct bpf_kernel_rule_ctx context = {.sample_hash=1};
  result = object->methods->step(object, 7);
  if (result < 0) break;
  ebpfos_rule_cache_init(&inner_cache, (void **)&inner, &l6_original,
   &l6_resolver, methods_type, sizeof(l6_original), &context);
  result = ebpfos_rule_cache_resolve(&inner_cache, object->cache.decision, GFP_KERNEL);
  if (!result) result = inner->step(object, 7);
  ebpfos_rule_cache_destroy(&inner_cache);break;
 }
 case L6_PREPARE:
  result = object->methods->step(object, 7);
  if (result < 0) break;
  result = 0;
  if (object->prepared) {result = -EBUSY;break;}
  /* Queue captures both a code pointer and the complete decision. No rule
   * runs on the softirq path, including after removal of its originating link. */
  object->queued = ebpfos_rule_decision_get(object->cache.decision);
  object->napi.poll = object->methods->poll;
  ebpfos_rule_decision_put(object->poll_decision);object->poll_decision = NULL;
  object->prepared = true;break;
 case L6_ASYNC:
  if (!object->prepared) {result = -EINVAL;break;}
  goto run_async;
 case L6_ORPHAN:
  if (object->prepared) {result = -EBUSY;break;}
  object->napi.poll = orphan_poll;
  ebpfos_rule_decision_put(object->poll_decision);object->poll_decision = NULL;
  object->prepared = true;
run_async:
  reinit_completion(&object->done);napi_schedule(&object->napi);
  if (!wait_for_completion_timeout(&object->done, 5 * HZ)) {result = -ETIMEDOUT;break;}
  /* Completion wakes the waiter before the callback returns. Wait for the
   * network grace period before releasing its decision or declaring quiet. */
  synchronize_net();
  result = object->async_result;object->prepared = false;
  ebpfos_rule_decision_put(object->queued);object->queued = NULL;
  ebpfos_operations_put(object->async_operations);object->async_operations = NULL;break;
 case L6_COST: {
  result = measure_cost(object, (void __user *)argument);break;
 }
 default: result = -EINVAL;
 }
out:
 mutex_unlock(&object->lock);return result;
}
static const struct file_operations l6_files = {
 .owner=THIS_MODULE,.open=open_object,.release=close_object,.unlocked_ioctl=command,
};
static struct miscdevice device = {.minor=MISC_DYNAMIC_MINOR,.name="l6-rules",.fops=&l6_files};
static int __init start(void)
{
 methods_type = btf_module_type_id(THIS_MODULE, l6_methods_btf[0]);
 if (!methods_type) return -ENOENT;
 network = alloc_netdev(0, "l6net%d", NET_NAME_UNKNOWN, ether_setup);
 if (!network) return -ENOMEM;
 if (misc_register(&device)) {free_netdev(network);return -ENODEV;}
 return 0;
}
static void __exit finish(void) { misc_deregister(&device);free_netdev(network); }
module_init(start);module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("L6 rule decisions and NET_RX inheritance focused controls");
