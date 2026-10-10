// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: a set IF bit and recognition of pending IRQs differ. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <asm/apic.h>
#include <asm/irq_vectors.h>
#include <asm/irq_regs.h>
#include <asm/processor-flags.h>

#define TRIALS 64
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, marker, phase, failures, interrupts, first_entries, fallback_entries, before_store, after_store;
struct observation {
 unsigned int phase, marker, cpu, pc, hard, irq_disabled, saved_regs, saved_irq;
};
static struct observation irq;
static unsigned long flags_now(void)
{
 unsigned long flags;
 asm volatile("pushfq; popq %0" : "=r"(flags) :: "memory");
 return flags;
}
static unsigned int enabled(unsigned long flags) { return !!(flags & X86_EFLAGS_IF); }
static unsigned int pending_timer(void)
{
 /* The exported APIC driver reads this CPU's real IRR, without depending on
  * unexported static-call sites used by the inline apic_read convenience API. */
 u32 irr = apic->read(APIC_IRR + APIC_VECTOR_TO_REG_OFFSET(LOCAL_TIMER_VECTOR));
 return !!(irr & (1U << APIC_VECTOR_TO_BIT_NUMBER(LOCAL_TIMER_VECTOR)));
}
static enum hrtimer_restart tick(struct hrtimer *unused)
{
 struct pt_regs *regs = get_irq_regs();
 irq.phase = READ_ONCE(phase); irq.marker = READ_ONCE(marker);
 irq.cpu = raw_smp_processor_id(); irq.pc = preempt_count(); irq.hard = in_hardirq();
 irq.irq_disabled = irqs_disabled(); irq.saved_regs = !!regs;
 if (regs) irq.saved_irq = enabled(regs->flags);
 ++interrupts; smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}
static int worker(void *unused)
{
 unsigned int mode, trial, cases = 0, vector;
 preempt_disable(); vector = apic->read(APIC_LVTT) & 0xff; preempt_enable();
 pr_info("PX3_STI_SETUP online_cpus=%u vector=%u lvtt_vector=%u\n", num_online_cpus(), LOCAL_TIMER_VECTOR, vector);
 if (vector != LOCAL_TIMER_VECTOR) { ++failures; goto finish; }
 for (mode = 0; mode < 4; ++mode)
  for (trial = 0; trial < TRIALS; ++trial) {
   unsigned long original_flags = flags_now(), saved_flags, enable_flags;
   unsigned long left = 10000000UL;
   unsigned int original_pc = preempt_count(), cpu, pc, prepared, prepare_timeout;
   unsigned int first_delivered, first_marker, pending_after, pulse_irq, final_irq, errors, timeout;
   u64 begin, prepare_ns, wait_ns;
   memset(&irq, 0, sizeof(irq)); delivered = 0; marker = 0; phase = 1;
   preempt_disable(); cpu = raw_smp_processor_id(); pc = preempt_count(); local_irq_save(saved_flags);
   enable_flags = flags_now() | X86_EFLAGS_IF;
   begin = ktime_get_ns();
   hrtimer_start(&timer, ns_to_ktime(500000), HRTIMER_MODE_REL_PINNED_HARD);
   /* Wait beyond the timer deadline and observe a real pending local-timer bit.
    * The 100-ms bound reports setup failure without an unbounded IRQ-off wait. */
   prepared = 0;
   while (ktime_get_ns() - begin < 100000000ULL) {
    if (ktime_get_ns() - begin >= 1000000ULL && pending_timer()) { prepared = 1; break; }
    cpu_relax();
   }
   prepare_ns = ktime_get_ns() - begin; prepare_timeout = !prepared;
   if (prepared) {
    switch (mode) {
    case 0:
     asm volatile("sti; cli" ::: "memory");
     break;
    case 1:
     asm volatile("sti; movl $1, %0; cli" : "+m"(marker) :: "memory");
     break;
    case 2:
     asm volatile("pushq %1; popfq; movl $1, %0; cli"
                  : "+m"(marker) : "r"(enable_flags) : "memory", "cc");
     break;
    case 3:
     asm volatile("sti; sti; movl $1, %0; cli" : "+m"(marker) :: "memory");
     break;
    }
   }
   pulse_irq = enabled(flags_now()); first_delivered = smp_load_acquire(&delivered);
   first_marker = READ_ONCE(marker); pending_after = pending_timer();
   if (!first_delivered) {
    /* Separate, clearly labelled window joins any delayed callback. */
    WRITE_ONCE(phase, 2); WRITE_ONCE(marker, 2);
    asm volatile("sti\n"
                 "3: cmpl $0, %[delivery]\n\tjne 4f\n\tpause\n\tdecq %[left]\n\tjnz 3b\n"
                 "4: cli"
                 : [left] "+&r"(left) : [delivery] "m"(delivered) : "memory", "cc");
   }
   final_irq = enabled(flags_now()); wait_ns = ktime_get_ns() - begin;
   timeout = !smp_load_acquire(&delivered);
   errors = cpu != 1 || cpu != raw_smp_processor_id() || pc != preempt_count() || pulse_irq || final_irq;
   local_irq_restore(saved_flags); preempt_enable();
   errors += original_pc != preempt_count() || enabled(flags_now()) != enabled(original_flags);
   hrtimer_cancel(&timer); /* Join before publishing or reusing callback storage. */
   first_entries += first_delivered; fallback_entries += !first_delivered && !timeout;
   before_store += first_delivered && irq.marker == 0; after_store += first_delivered && irq.marker == 1;
   failures += !!(prepare_timeout || timeout || errors || !enabled(original_flags) || irq.cpu != cpu ||
                 !irq.hard || !irq.irq_disabled || !irq.saved_regs || !irq.saved_irq ||
                 irq.phase != (first_delivered ? 1 : 2) ||
                 (!first_delivered && irq.marker != 2) ||
                 (mode == 0 && (first_delivered || !pending_after)) ||
                 (mode == 1 && first_delivered && irq.marker != 1));
   ++cases;
   pr_info("PX3_STI_CASE mode=%u trial=%u task_cpu=%u task_pc=%u original_irq=%u pending_before=%u prepare_timeout=%u prepare_ns=%llu first_delivered=%u first_marker=%u pending_after=%u pulse_irq=%u callback_phase=%u callback_marker=%u callback_cpu=%u callback_pc=%u callback_hard=%u callback_irq=%u saved_regs=%u saved_irq=%u final_irq=%u ambient_irq=%u context_errors=%u timeout=%u wait_ns=%llu\n",
           mode, trial, cpu, pc, enabled(original_flags), prepared, prepare_timeout, prepare_ns, first_delivered,
           first_marker, pending_after, pulse_irq, irq.phase, irq.marker, irq.cpu, irq.pc, irq.hard,
           !irq.irq_disabled, irq.saved_regs, irq.saved_irq, final_irq, enabled(flags_now()), errors, timeout, wait_ns);
   if (failures) goto finish;
  }
finish:
 pr_info("PX3_STI_RESULT cases=%u interrupts=%u first_entries=%u fallback_entries=%u before_store=%u after_store=%u failures=%u\n",
         cases, interrupts, first_entries, fallback_entries, before_store, after_store, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-sti-shadow");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 /* Binding before first wake also prevents startup default-affinity reset. */
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: pending IRQ recognition after STI versus POPFQ");
