// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* L8 Native diagnostic owner. ext4's dispatch itself gains no resolver or
 * view test; its table address is unchanged. The read wrapper preserves I/O. */
#include <linux/ebpfos_ptview.h>
#include <linux/ebpfos_rule_cache.h>
#include <linux/ebpfos_operations.h>
#include <linux/btf_ids.h>
#include <linux/bpf_operations.h>
#include <linux/btf.h>
#include <linux/completion.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/kthread.h>
#include <linux/hrtimer.h>
#include <linux/miscdevice.h>
#include <linux/mm.h>
#include <linux/module.h>
#include <linux/perf_event.h>
#include <linux/sched/mm.h>
#include <linux/timer.h>
#include <linux/uaccess.h>
#include <linux/workqueue.h>
#include <asm/tsc.h>
#include <asm/tlbflush.h>
#include "ptview_fixture.h"
#define BODY __attribute__((__noinline__,optnone)) __visible
struct l8_methods { long (*step)(long); };
long l8_original_step(long);
long l8_selected_step(long);
long l8_direct_caller(long);
BODY long l8_selected_step(long x) { return x + 117; }
/* optnone prevents LTO/constant propagation from removing the direct call. */
BODY long l8_direct_caller(long x) { return l8_original_step(x); }
const struct l8_methods l8_original_methods = {.step = l8_original_step};
BTF_ID_LIST(l8_types)
BTF_ID(struct, l8_methods)
static u32 methods_type;
static struct ebpfos_ptview *selected_view;
static bool native_only;
module_param(native_only, bool, 0400);
static const struct file_operations *ext4_ops;
static ssize_t (*original_read)(struct kiocb *, struct iov_iter *);
static atomic64_t selected_reads = ATOMIC64_INIT(0);
static unsigned long entry;
static unsigned char cross_page[2 * PAGE_SIZE] __aligned(PAGE_SIZE) = {
 [PAGE_SIZE - 4] = 0x5a, [PAGE_SIZE + 5] = 0xa5,
};
static u64 before_table_leaf, before_entry_leaf;
static DEFINE_MUTEX(owner_lock);
static DECLARE_COMPLETION(work_gate);
static DECLARE_COMPLETION(work_done);
static struct mm_struct *queued_mm;
static struct ebpfos_rule_decision *queued_decision;
static struct l8_work_result work_result;
static struct work_struct selected_work;
static struct timer_list selected_timer;
static struct completion timer_done;
static struct completion hardirq_done;
static struct hrtimer hard_timer;
static enum hrtimer_restart hard_timer_fn(struct hrtimer *timer)
{
 work_result.hardirq_global = l8_direct_caller(7);
 work_result.hardirq_context = !!in_hardirq();
 complete(&hardirq_done);return HRTIMER_NORESTART;
}

static struct task_struct *lazy_thread;
static struct completion lazy_ready;
static struct l8_lazy_result lazy_result;
static int lazy_borrower(void *opaque)
{
 struct mm_struct *mm = opaque;
 preempt_disable();
 kthread_use_mm(mm);kthread_unuse_mm(mm);
 lazy_result.before = l8_direct_caller(7);
 complete(&lazy_ready);
 while (!kthread_should_stop()) cpu_relax();
 lazy_result.after = l8_direct_caller(7);
 preempt_enable();return 0;
}

static ssize_t selected_read(struct kiocb *iocb, struct iov_iter *iter)
{
 atomic64_inc(&selected_reads);
 return original_read(iocb, iter);
}

static void selected_timer_fn(struct timer_list *timer)
{
 unsigned long token;
 work_result.timer_global = l8_direct_caller(7);
 token = ebpfos_ptview_work_enter(queued_mm);
 work_result.timer_selected = l8_direct_caller(7);
 ebpfos_ptview_global_exit(token);
 work_result.timer_after = l8_direct_caller(7);
 complete(&timer_done);
}

static void selected_work_fn(struct work_struct *work)
{
 wait_for_completion(&work_gate);
 kthread_use_mm(queued_mm);
 work_result.work = l8_direct_caller(7);
 reinit_completion(&hardirq_done);
 hrtimer_start(&hard_timer, ns_to_ktime(1000000), HRTIMER_MODE_REL_HARD);
 wait_for_completion(&hardirq_done);
 /* Exercise default softirq, followed by explicitly inherited work. */
 reinit_completion(&timer_done);
 mod_timer(&selected_timer, jiffies + 1);
 wait_for_completion(&timer_done);
 kthread_unuse_mm(queued_mm);
 work_result.worker_after = l8_direct_caller(7);
 mmput(queued_mm);queued_mm = NULL;
 ebpfos_rule_decision_put(queued_decision);queued_decision = NULL;
 complete(&work_done);
}

static struct ebpfos_rule_decision *resolve(bool native)
{
 struct bpf_kernel_rule_ctx context;
 ebpfos_rule_context(&context, 0, (unsigned long)ext4_ops);
 if (native) context.cgroup = 0;
 return ebpfos_rule_resolve(&context, GFP_KERNEL);
}

static int bind_rule(void)
{
 struct ebpfos_rule_decision *decision = resolve(false);
 struct ebpfos_operations *operations;
 int error;
 if (IS_ERR(decision)) return PTR_ERR(decision);
 operations = ebpfos_rule_operations(decision, &l8_original_methods, methods_type, sizeof(l8_original_methods));
 error = ebpfos_ptview_bind(operations ? selected_view : NULL);
 ebpfos_operations_put(operations);ebpfos_rule_decision_put(decision);
 return error;
}

static struct perf_event *counter(u32 cache, int *error)
{
 struct perf_event_attr attr = {
  .type = PERF_TYPE_HW_CACHE, .size = sizeof(attr),
  .config = cache | (PERF_COUNT_HW_CACHE_OP_READ << 8) | (PERF_COUNT_HW_CACHE_RESULT_MISS << 16),
  .exclude_hv = 1, .disabled = 1,
 };
 struct perf_event *event = perf_event_create_kernel_counter(&attr, -1, current, NULL, NULL);
 *error = IS_ERR(event) ? PTR_ERR(event) : 0;
 return IS_ERR(event) ? NULL : event;
}

static int benchmark(struct l8_bench *result)
{
 struct ebpfos_rule_decision *canary, *native;
 struct ebpfos_rule_cache cache;
 const struct l8_methods *methods = &l8_original_methods;
 struct bpf_kernel_rule_ctx context;
 struct perf_event *dtlb, *itlb;
 u64 enabled, running, before_ns, before_cycles, sum = 0;
 unsigned long flags, outer_token = 0;
 unsigned int i;
 if (result->iterations > 100000 || !result->iterations || result->arm > 3) return -EINVAL;
 canary = resolve(false);if (IS_ERR(canary)) return PTR_ERR(canary);
 native = resolve(true);if (IS_ERR(native)) {ebpfos_rule_decision_put(canary);return PTR_ERR(native);}
 ebpfos_rule_context(&context, 0, 0);
 ebpfos_rule_cache_init(&cache, (void **)&methods, &l8_original_methods,
  &l8_original_methods, methods_type, sizeof(l8_original_methods), &context);
 dtlb = counter(PERF_COUNT_HW_CACHE_DTLB, &result->dtlb_error);
 itlb = counter(PERF_COUNT_HW_CACHE_ITLB, &result->itlb_error);
 if (dtlb) perf_event_enable(dtlb);
 if (itlb) perf_event_enable(itlb);
 /* Same IRQ exclusion and direct call sites in every arm. Arm 0 is Native,
  * arm 1 the real L6 inherited owner handoff, arm 2 two view transitions,
  * arm 3 a request for the already-current view. Publication is not timed. */
 local_irq_save(flags);
 if (result->arm == 1) outer_token = ebpfos_ptview_global_enter();
 before_ns = ktime_get_ns();before_cycles = rdtsc_ordered();
 for (i = 0; i < result->iterations; ++i) {
  unsigned long token;
  switch (result->arm) {
  case 1:
   ebpfos_rule_cache_quiescent_inherit(&cache, canary);
   sum += methods->step(i) + !!READ_ONCE(ext4_ops->read_iter);
   ebpfos_rule_cache_quiescent_inherit(&cache, native);
   sum += methods->step(i) + !!READ_ONCE(ext4_ops->read_iter);
   break;
  case 2:
   token = ebpfos_ptview_global_enter();
   sum += l8_direct_caller(i) + !!READ_ONCE(ext4_ops->read_iter);
   ebpfos_ptview_global_exit(token);
   sum += l8_direct_caller(i) + !!READ_ONCE(ext4_ops->read_iter);
   break;
  case 3:
   token = ebpfos_ptview_work_enter(current->mm);
   sum += l8_direct_caller(i) + !!READ_ONCE(ext4_ops->read_iter);
   ebpfos_ptview_global_exit(token);
   sum += l8_direct_caller(i) + !!READ_ONCE(ext4_ops->read_iter);
   break;
  default:
   sum += l8_direct_caller(i) + !!READ_ONCE(ext4_ops->read_iter);sum += l8_direct_caller(i) + !!READ_ONCE(ext4_ops->read_iter);
  }
 }
 result->cycles = rdtsc_ordered() - before_cycles;
 result->ns = ktime_get_ns() - before_ns;
 ebpfos_ptview_global_exit(outer_token);
 local_irq_restore(flags);
 result->checksum = sum;
 if (dtlb) {
  perf_event_disable(dtlb);result->dtlb = perf_event_read_value(dtlb, &enabled, &running);
  if (enabled != running) result->dtlb_error = -EAGAIN;
  perf_event_release_kernel(dtlb);
 }
 if (itlb) {
  perf_event_disable(itlb);result->itlb = perf_event_read_value(itlb, &enabled, &running);
  if (enabled != running) result->itlb_error = -EAGAIN;
  perf_event_release_kernel(itlb);
 }
 /* Separate serialized probes expose refill cost even when the KVM PMU
  * does not provide cache/TLB events. They measure access latency including
  * RDTSC fences and call/load overhead, not an isolated hardware miss. */
 local_irq_save(flags);
 if (result->arm == 1) outer_token = ebpfos_ptview_global_enter();
 for (i = 0; i < 1000; ++i) {
  unsigned long token = 0;
  u64 start = rdtsc_ordered();
  switch (result->arm) {
  case 1: ebpfos_rule_cache_quiescent_inherit(&cache, canary);break;
  case 2: token = ebpfos_ptview_global_enter();break;
  case 3: token = ebpfos_ptview_work_enter(current->mm);break;
  }
  result->boundary_cycles += rdtsc_ordered() - start;
  start = rdtsc_ordered();
  if (result->arm == 1) sum += methods->step(i);
  else sum += l8_direct_caller(i);
  result->instruction_probe_cycles += rdtsc_ordered() - start;
  start = rdtsc_ordered();
  sum += !!READ_ONCE(ext4_ops->read_iter);
  result->data_probe_cycles += rdtsc_ordered() - start;
  if (result->arm == 1) ebpfos_rule_cache_quiescent_inherit(&cache, native);
  else ebpfos_ptview_global_exit(token);
 }
 if (result->arm == 1) ebpfos_ptview_global_exit(outer_token);
 local_irq_restore(flags);
 barrier_data(sum);
 ebpfos_rule_cache_destroy(&cache);
 ebpfos_rule_decision_put(canary);ebpfos_rule_decision_put(native);
 return 0;
}

static long l8_ioctl(struct file *file, unsigned int command, unsigned long arg)
{
 long error = 0;
 if (!capable(CAP_SYS_ADMIN)) return -EPERM;
 mutex_lock(&owner_lock);
 switch (command) {
 case L8_CAPS: {
  struct l8_caps caps = {.cr3 = __native_read_cr3(), .cr4 = native_read_cr4(),
   .pcid = boot_cpu_has(X86_FEATURE_PCID), .invpcid = boot_cpu_has(X86_FEATURE_INVPCID),
   .pti = boot_cpu_has(X86_FEATURE_PTI), .la57 = pgtable_l5_enabled()};
  error = copy_to_user((void __user *)arg, &caps, sizeof(caps)) ? -EFAULT : 0;
  break;
 }
 case L8_LAZY_START:
  if (lazy_thread) {error = -EBUSY;break;}
  init_completion(&lazy_ready);
  lazy_thread = kthread_create(lazy_borrower, current->mm, "ptview-lazy");
  if (IS_ERR(lazy_thread)) {error = PTR_ERR(lazy_thread);lazy_thread = NULL;break;}
  kthread_bind(lazy_thread, 2);wake_up_process(lazy_thread);
  wait_for_completion(&lazy_ready);break;
 case L8_LAZY_END:
  if (!lazy_thread) {error = -ENOENT;break;}
  kthread_stop(lazy_thread);lazy_thread = NULL;
  error = copy_to_user((void __user *)arg, &lazy_result, sizeof(lazy_result)) ? -EFAULT : 0;
  break;
 case L8_BIND: error = bind_rule();break;
 case L8_PROBE: {
  struct l8_probe probe = {
   .table_va = (unsigned long)ext4_ops, .entry_va = entry,
   .table_leaf = ebpfos_ptview_leaf(current->mm, (unsigned long)ext4_ops),
   .entry_leaf = ebpfos_ptview_leaf(current->mm, entry),
   .original_table_leaf = ebpfos_ptview_leaf(NULL, (unsigned long)ext4_ops),
   .original_entry_leaf = ebpfos_ptview_leaf(NULL, entry),
   .neighbour_leaf = ebpfos_ptview_leaf(current->mm, ((unsigned long)ext4_ops & PAGE_MASK) + PAGE_SIZE),
   .before_table_leaf = before_table_leaf, .before_entry_leaf = before_entry_leaf,
   .original_neighbour_leaf = ebpfos_ptview_leaf(NULL, ((unsigned long)ext4_ops & PAGE_MASK) + PAGE_SIZE),
   .reads = atomic64_read(&selected_reads), .direct_result = l8_direct_caller(7),
  };
  unsigned long flags;
  memcpy(&probe.cross_page_value, cross_page + PAGE_SIZE - 3, sizeof(probe.cross_page_value));
  probe.cross_page_neighbours = cross_page[PAGE_SIZE - 4] | (cross_page[PAGE_SIZE + 5] << 8);
  local_irq_save(flags);
  probe.same_view_token = ebpfos_ptview_work_enter(current->mm);
  ebpfos_ptview_global_exit(probe.same_view_token);
  local_irq_restore(flags);
  error = copy_to_user((void __user *)arg, &probe, sizeof(probe)) ? -EFAULT : 0;
  break;
 }
 case L8_QUEUE:
  if (queued_mm) {error = -EBUSY;break;}
  queued_decision = resolve(false);
  if (IS_ERR(queued_decision)) {error = PTR_ERR(queued_decision);queued_decision = NULL;break;}
  queued_mm = current->mm;mmget(queued_mm);
  reinit_completion(&work_gate);reinit_completion(&work_done);
  queue_work(system_unbound_wq, &selected_work);break;
 case L8_RELEASE: complete(&work_gate);break;
 case L8_WORK:
  /* Drop the control mutex before waiting on a worker. */
  mutex_unlock(&owner_lock);
  if (!wait_for_completion_timeout(&work_done, 10 * HZ)) return -ETIMEDOUT;
  return copy_to_user((void __user *)arg, &work_result, sizeof(work_result)) ? -EFAULT : 0;
 case L8_BENCH: {
  struct l8_bench result;
  if (copy_from_user(&result, (void __user *)arg, sizeof(result))) {error = -EFAULT;break;}
  error = benchmark(&result);
  if (!error && copy_to_user((void __user *)arg, &result, sizeof(result))) error = -EFAULT;
  break;
 }
 default: error = -ENOTTY;
 }
 mutex_unlock(&owner_lock);return error;
}

static const struct file_operations control_ops = {.owner = THIS_MODULE, .unlocked_ioctl = l8_ioctl};
static struct miscdevice device = {.minor = MISC_DYNAMIC_MINOR, .name = "l8-ptview", .fops = &control_ops};

static int __init l8_init(void)
{
 unsigned char jump[5] = {0xe9};
 s64 displacement;
 void *read = selected_read;
 u64 cross_value = 0x1122334455667788ULL;
 struct ebpfos_ptview_change changes[3];
 methods_type = btf_module_type_id(THIS_MODULE, l8_types[0]);
 if (!methods_type) return -ENOENT;
 ext4_ops = (void *)ebpfos_ptview_symbol("ext4_file_operations");
 entry = ebpfos_ptview_entry((unsigned long)l8_original_step);
 if (!ext4_ops || !entry) return -ENOENT;
 original_read = ext4_ops->read_iter;
 before_table_leaf = ebpfos_ptview_leaf(NULL, (unsigned long)ext4_ops);
 before_entry_leaf = ebpfos_ptview_leaf(NULL, entry);
 displacement = (unsigned long)l8_selected_step - entry - sizeof(jump);
 if (displacement != (s32)displacement) return -ERANGE;
 *(s32 *)(jump + 1) = displacement;
 changes[0] = (struct ebpfos_ptview_change){(unsigned long)&ext4_ops->read_iter, &read, sizeof(read)};
 changes[1] = (struct ebpfos_ptview_change){entry, jump, sizeof(jump)};
 changes[2] = (struct ebpfos_ptview_change){(unsigned long)(cross_page + PAGE_SIZE - 3), &cross_value, sizeof(cross_value)};
 if (!native_only) {
  selected_view = ebpfos_ptview_prepare(changes, ARRAY_SIZE(changes), THIS_MODULE);
  if (IS_ERR(selected_view)) return PTR_ERR(selected_view);
 }
 INIT_WORK(&selected_work, selected_work_fn);init_completion(&timer_done);
 init_completion(&hardirq_done);
 hrtimer_setup(&hard_timer, hard_timer_fn, CLOCK_MONOTONIC, HRTIMER_MODE_REL_HARD);
 timer_setup(&selected_timer, selected_timer_fn, 0);
 {int error = misc_register(&device);if (error) ebpfos_ptview_put(selected_view);return error;}
}
static void __exit l8_exit(void)
{
 if (lazy_thread) kthread_stop(lazy_thread);
 complete(&work_gate);flush_work(&selected_work);timer_delete_sync(&selected_timer);hrtimer_cancel(&hard_timer);
 misc_deregister(&device);ebpfos_ptview_put(selected_view);
}
module_init(l8_init);module_exit(l8_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("L8 per-view mapping diagnostic owner");
