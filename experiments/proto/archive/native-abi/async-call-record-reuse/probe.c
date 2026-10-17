// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic; early reuse deliberately omits callback serialization,
 * while retaining every allocation. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/smp.h>
#include <linux/mm.h>
#include <linux/ktime.h>

#define ROUNDS 64
#define LIMIT_NS (2ULL * NSEC_PER_SEC)
#define INITIAL_A 0x11111111ULL
#define INITIAL_B 0x22222222ULL
#define FINISHED_A 0xaaaa0000ULL
#define FINISHED_B 0xbbbb0000ULL
struct payload {
 u64 *page;
 u64 value;
 unsigned int entered, release, ack, inside;
 unsigned int cpu, hard, irq, unlocked, timeout, changed;
};
static call_single_data_t call_record;
static struct payload old_payload, new_payload;
static struct task_struct *targets[2], *controller_task;
static struct page *pages[2];
static unsigned int target_ready[2], stopping;
static unsigned int cases, failures;
static int controller_error;
static DECLARE_COMPLETION(controller_done);

static bool await(unsigned int *flag)
{
 u64 begin = ktime_get_ns();
 while (!smp_load_acquire(flag)) {
  if (ktime_get_ns() - begin > LIMIT_NS)
   return false;
  cpu_relax();
 }
 return true;
}

static void callback(struct payload *p, bool block)
{
 unsigned int pc = preempt_count();
 bool irq = irqs_disabled();
 p->cpu = raw_smp_processor_id();
 p->hard = in_hardirq() ? 1 : 0;
 p->irq = irq;
 p->unlocked = !(READ_ONCE(call_record.node.u_flags) & CSD_FLAG_LOCK);
 WRITE_ONCE(p->inside, 1);
 smp_store_release(&p->entered, 1);
 if (block && !await(&p->release))
  p->timeout = 1;
 WRITE_ONCE(*p->page, p->value);
 p->changed = pc != preempt_count() || irq != irqs_disabled();
 WRITE_ONCE(p->inside, 0);
 /* This acknowledgment follows the page store. Full return is joined below. */
 smp_store_release(&p->ack, 1);
}
static void old_callback(void *info) { callback(info, true); }
static void new_callback(void *info) { callback(info, false); }
static void joined(void *unused) { }

static int target(void *arg)
{
 unsigned int index = (unsigned long)arg;
 /* Keep the target out of polling idle so dispatch is an actual hard IPI. */
 preempt_disable();
 smp_store_release(&target_ready[index], 1);
 while (!smp_load_acquire(&stopping))
  cpu_relax();
 preempt_enable();
 return 0;
}

static int controller(void *unused)
{
 unsigned int mode, round;
 for (mode = 0; mode < 2; ++mode)
  for (round = 0; round < ROUNDS; ++round) {
   unsigned int bad, overlap, old_pending, field_new;
   u64 before, after;
   int first_rc, second_rc;
   memset(&old_payload, 0, sizeof(old_payload));
   memset(&new_payload, 0, sizeof(new_payload));
   old_payload.page = page_address(pages[0]);
   new_payload.page = page_address(pages[1]);
   old_payload.value = FINISHED_A | round;
   new_payload.value = FINISHED_B | round;
   WRITE_ONCE(*old_payload.page, INITIAL_A);
   WRITE_ONCE(*new_payload.page, INITIAL_B);
   INIT_CSD(&call_record, old_callback, &old_payload);
   first_rc = smp_call_function_single_async(1, &call_record);
   if (first_rc || !await(&old_payload.entered)) {
    controller_error = first_rc ? first_rc : -ETIMEDOUT;
    goto abort;
   }
   if (mode) {
    /* Valid control: join the old invocation before changing its call record. */
    smp_store_release(&old_payload.release, 1);
    if (!await(&old_payload.ack)) {
     controller_error = -ETIMEDOUT;
     goto abort;
    }
    smp_call_function_single(1, joined, NULL, 1);
   }
   /* Observe real queue ownership; do not reset the flag before resubmission. */
   if (READ_ONCE(call_record.node.u_flags) & CSD_FLAG_LOCK) {
    controller_error = -EBUSY;
    goto abort;
   }
   WRITE_ONCE(call_record.func, new_callback);
   WRITE_ONCE(call_record.info, &new_payload);
   second_rc = smp_call_function_single_async(2, &call_record);
   if (second_rc || !await(&new_payload.ack)) {
    controller_error = second_rc ? second_rc : -ETIMEDOUT;
    goto abort;
   }
   /* The new callback has published completion while old is paused in mode 0. */
   before = READ_ONCE(*old_payload.page);
   overlap = READ_ONCE(old_payload.inside);
   old_pending = !smp_load_acquire(&old_payload.ack);
   field_new = READ_ONCE(call_record.info) == &new_payload &&
               READ_ONCE(call_record.func) == new_callback;
   smp_store_release(&old_payload.release, 1);
   if (!await(&old_payload.ack)) {
    controller_error = -ETIMEDOUT;
    goto abort;
   }
   /* Acks order stores; joins also exhaust each callback's return path. */
   smp_call_function_single(1, joined, NULL, 1);
   smp_call_function_single(2, joined, NULL, 1);
   after = READ_ONCE(*old_payload.page);
   bad = first_rc || second_rc || !field_new ||
         before != (mode ? old_payload.value : INITIAL_A) ||
         after != old_payload.value ||
         READ_ONCE(*new_payload.page) != new_payload.value ||
         overlap != !mode || old_pending != !mode ||
         old_payload.cpu != 1 || new_payload.cpu != 2 ||
         !old_payload.hard || !new_payload.hard ||
         !old_payload.irq || !new_payload.irq ||
         !old_payload.unlocked || !new_payload.unlocked ||
         old_payload.timeout || new_payload.timeout ||
         old_payload.changed || new_payload.changed;
   pr_info("PX3_REUSE_CASE mode=%u round=%u first_rc=%d second_rc=%d overlap=%u old_pending=%u field_new=%u old_before=%llu old_after=%llu new_after=%llu late_store=%u old_cpu=%u new_cpu=%u old_hard=%u new_hard=%u old_irq=%u new_irq=%u old_unlocked=%u new_unlocked=%u old_timeout=%u new_timeout=%u old_changed=%u new_changed=%u bad=%u\n",
           mode, round, first_rc, second_rc, overlap, old_pending, field_new,
           before, after, READ_ONCE(*new_payload.page), before != after,
           old_payload.cpu, new_payload.cpu, old_payload.hard, new_payload.hard,
           old_payload.irq, new_payload.irq, old_payload.unlocked,
           new_payload.unlocked, old_payload.timeout, new_payload.timeout,
           old_payload.changed, new_payload.changed, bad);
   ++cases;
   failures += bad;
  }
 goto done;
abort:
 smp_store_release(&old_payload.release, 1);
 smp_call_function_single(1, joined, NULL, 1);
 smp_call_function_single(2, joined, NULL, 1);
done:
 complete(&controller_done);
 return 0;
}

static int __init start(void)
{
 unsigned int index;
 int err = 0;
 if (num_online_cpus() != 4)
  return -ENODEV;
 for (index = 0; index < 2; ++index) {
  pages[index] = alloc_page(GFP_KERNEL);
  if (!pages[index]) { err = -ENOMEM; goto cleanup; }
  targets[index] = kthread_create_on_cpu(target, (void *)(unsigned long)index,
                                        index + 1, "px3-reuse/%u");
  if (IS_ERR(targets[index])) {
   err = PTR_ERR(targets[index]); targets[index] = NULL; goto cleanup;
  }
  wake_up_process(targets[index]);
  if (!await(&target_ready[index])) { err = -ETIMEDOUT; goto cleanup; }
 }
 controller_task = kthread_create_on_cpu(controller, NULL, 0, "px3-source/%u");
 if (IS_ERR(controller_task)) {
  err = PTR_ERR(controller_task); controller_task = NULL; goto cleanup;
 }
 wake_up_process(controller_task);
 wait_for_completion(&controller_done);
 kthread_stop(controller_task);
 err = controller_error ? controller_error : failures ? -EINVAL : 0;
cleanup:
 smp_store_release(&stopping, 1);
 for (index = 0; index < 2; ++index) {
  if (targets[index]) kthread_stop(targets[index]);
  if (pages[index]) __free_page(pages[index]);
 }
 pr_info("PX3_REUSE_RESULT cases=%u callbacks=%u failures=%u error=%d\n",
         cases, cases * 2, failures, err);
 return err;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
