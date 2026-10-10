// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: memory bit-string indexing extends the named operand. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <linux/mm.h>
#include <linux/vmalloc.h>
#include <linux/tracepoint.h>
#include <asm/asm.h>
#include <asm/pgtable.h>

#define TRIALS 16
#define WORDS (PAGE_SIZE / sizeof(u64))
#define GUARD 0xa5a5a5a5a5a5a5a5ULL
static const long indices[] = { -64, -1, 0, 63, 64, 127 };
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static struct tracepoint *fault_tp;
static struct page *page;
static u64 *mapping, *operand;
static unsigned int delivered, active, form, failures, interrupts, faults, successes, changes;
static long bit_index;
static u64 old_prev, old_base;
struct observation {
 u64 prev_after, base_after, input, elapsed_ns;
 unsigned int carry, fault, guards, fault_entries, pf_error;
 long fault_delta;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
 unsigned int fault_cpu, fault_hard, fault_irq;
};
static struct observation obs;
static void locate_fault_tracepoint(struct tracepoint *tp, void *unused)
{
 if (!strcmp(tp->name, "page_fault_kernel")) fault_tp = tp;
}
static void observe_fault(void *unused, unsigned long address, struct pt_regs *regs,
                          unsigned long error_code)
{
 unsigned long guard = (unsigned long)mapping + PAGE_SIZE;
 if (!READ_ONCE(active) || raw_smp_processor_id() != 1 || address < guard || address >= guard + PAGE_SIZE) return;
 ++obs.fault_entries; obs.pf_error = error_code;
 obs.fault_delta = address - (unsigned long)operand;
 obs.fault_cpu = raw_smp_processor_id(); obs.fault_hard = in_hardirq(); obs.fault_irq = irqs_disabled();
}
static void operate(void)
{
 unsigned int fault = 0, word;
 u8 carry;
 u64 input = READ_ONCE(*operand), begin;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled(); obs.input = input;
 begin = ktime_get_ns(); WRITE_ONCE(active, 1);
 if (!form) {
  asm volatile("btq %[index], %[input]; setc %[carry]"
               : [carry] "=q"(carry) : [index] "r"(bit_index), [input] "r"(input) : "cc");
 } else if (form == 1) {
  asm volatile("1: btq %[index], %[mem]\n\tsetc %[carry]\n\tjmp 3f\n"
               "2: movl $1, %[fault]\n\tmovb $2, %[carry]\n3:\n" _ASM_EXTABLE(1b, 2b)
               : [carry] "=&q"(carry), [fault] "+&r"(fault)
               : [index] "r"(bit_index), [mem] "m"(*operand) : "memory", "cc");
 } else {
  /* The memory clobber covers the adjacent word selected by a negative index.
   * The spelling *operand alone is not the instruction's complete footprint. */
  asm volatile("1: btsq %[index], %[mem]\n\tsetc %[carry]\n\tjmp 3f\n"
               "2: movl $1, %[fault]\n\tmovb $2, %[carry]\n3:\n" _ASM_EXTABLE(1b, 2b)
               : [mem] "+m"(*operand), [carry] "=&q"(carry), [fault] "+&r"(fault)
               : [index] "r"(bit_index) : "memory", "cc");
 }
 WRITE_ONCE(active, 0); obs.elapsed_ns = ktime_get_ns() - begin;
 obs.carry = carry; obs.fault = fault;
 obs.prev_after = READ_ONCE(operand[-1]); obs.base_after = READ_ONCE(operand[0]);
 for (word = 0; word < WORDS - 2; ++word) obs.guards += READ_ONCE(mapping[word]) != GUARD;
 obs.cpu_after = raw_smp_processor_id(); obs.pc_after = preempt_count();
 obs.hard_after = in_hardirq(); obs.irq_after = irqs_disabled(); obs.pf_after = pagefault_disabled();
}
static enum hrtimer_restart tick(struct hrtimer *unused)
{
 operate(); ++interrupts; smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}
static int worker(void *unused)
{
 unsigned int context, index_slot, trial, cases = 0;
 for (context = 0; context < 2; ++context)
  for (form = 0; form < 3; ++form)
   for (index_slot = 0; index_slot < ARRAY_SIZE(indices); ++index_slot)
    for (trial = 0; trial < TRIALS; ++trial) {
     unsigned int original_pc = preempt_count(), original_irq = irqs_disabled();
     unsigned int original_pf = pagefault_disabled(), cpu, pc, timeout = 0, errors, word;
     unsigned int expected_fault, expected_carry, bit;
     u64 expected_prev, expected_base, begin, wait_ns = 0, selected;
     memset(&obs, 0, sizeof(obs)); delivered = 0; bit_index = indices[index_slot];
     for (word = 0; word < WORDS; ++word) mapping[word] = GUARD;
     /* Current and previous words differ at both bits 0 and 63; vary old CF. */
     old_base = (trial & 1) ? 0x8000000000000001ULL : 0;
     old_prev = old_base ^ 0x8000000000000001ULL;
     operand[-1] = old_prev; operand[0] = old_base;
     expected_fault = form && bit_index >= 64; bit = (unsigned long)bit_index & 63;
     selected = form && bit_index < 0 ? old_prev : old_base;
     expected_carry = expected_fault ? 2 : ((selected >> bit) & 1);
     expected_prev = old_prev; expected_base = old_base;
     if (form == 2 && !expected_fault) {
      if (bit_index < 0) expected_prev |= 1ULL << bit;
      else expected_base |= 1ULL << bit;
     }
     preempt_disable(); cpu = raw_smp_processor_id(); pc = preempt_count();
     if (context) {
      begin = ktime_get_ns();
      hrtimer_start(&timer, ns_to_ktime(500000), HRTIMER_MODE_REL_PINNED_HARD);
      while (!smp_load_acquire(&delivered) && ktime_get_ns() - begin < 1000000000ULL) cpu_relax();
      wait_ns = ktime_get_ns() - begin; timeout = !smp_load_acquire(&delivered);
     } else operate();
     errors = cpu != 1 || cpu != raw_smp_processor_id() || pc != preempt_count() || irqs_disabled() != original_irq;
     preempt_enable();
     if (context) hrtimer_cancel(&timer);
     errors += preempt_count() != original_pc || irqs_disabled() != original_irq || pagefault_disabled() != original_pf;
     errors += obs.cpu != cpu || obs.cpu_after != obs.cpu || obs.pc_after != obs.pc ||
               obs.hard_after != obs.hard || obs.irq_after != obs.irq_disabled || obs.pf_after != obs.pf_disabled;
     errors += context ? (!obs.hard || !obs.irq_disabled) : (obs.hard || obs.irq_disabled != original_irq || obs.pc != pc);
     failures += !!(timeout || errors || obs.guards || obs.input != old_base || obs.fault != expected_fault ||
                   obs.carry != expected_carry || obs.prev_after != expected_prev || obs.base_after != expected_base ||
                   obs.fault_entries != expected_fault || (expected_fault &&
                   (obs.pf_error != (form == 2 ? 2 : 0) || obs.fault_delta < 8 || obs.fault_delta >= 16 ||
                    obs.fault_cpu != cpu || obs.fault_hard != obs.hard || !obs.fault_irq)));
     faults += obs.fault; successes += !obs.fault;
     changes += obs.prev_after != old_prev || obs.base_after != old_base; ++cases;
     pr_info("PX3_BIT_CASE context=%u form=%u index=%ld trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u old_prev=%llu old_base=%llu input=%llu prev_after=%llu base_after=%llu carry=%u fault=%u guards=%u fault_entries=%u pf_error=%u fault_delta=%ld fault_cpu=%u fault_hard=%u fault_irq=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
             context, form, bit_index, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled,
             obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after, old_prev, old_base, obs.input,
             obs.prev_after, obs.base_after, obs.carry, obs.fault, obs.guards, obs.fault_entries, obs.pf_error,
             obs.fault_delta, obs.fault_cpu, obs.fault_hard, obs.fault_irq, obs.elapsed_ns, wait_ns, errors, timeout);
     if (failures) goto finish;
    }
finish:
 pr_info("PX3_BIT_RESULT cases=%u interrupts=%u faults=%u successes=%u changes=%u failures=%u\n",
         cases, interrupts, faults, successes, changes, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 pte_t *base_pte, *guard_pte;
 unsigned int base_level, guard_level, mapped, guard_present, setup_errors;
 int error;
 page = alloc_page(GFP_KERNEL | __GFP_ZERO);
 if (!page) return -ENOMEM;
 mapping = vmap(&page, 1, VM_MAP, PAGE_KERNEL);
 if (!mapping) { error = -ENOMEM; goto release; }
 operand = mapping + WORDS - 1;
 base_pte = lookup_address((unsigned long)operand, &base_level);
 guard_pte = lookup_address((unsigned long)mapping + PAGE_SIZE, &guard_level);
 mapped = base_pte && base_level == PG_LEVEL_4K && pte_present(*base_pte) && pte_write(*base_pte) &&
          vmalloc_to_page(mapping) == page;
 guard_present = guard_pte && pte_present(*guard_pte);
 setup_errors = !mapped || guard_present || ((unsigned long)operand & 7);
 pr_info("PX3_BIT_SETUP online_cpus=%u mapped=%u guard_present=%u operand_offset=%lu page_size=%lu setup_errors=%u\n",
         num_online_cpus(), mapped, guard_present, (unsigned long)operand & (PAGE_SIZE - 1), PAGE_SIZE, setup_errors);
 if (setup_errors) { error = -EINVAL; goto release; }
 for_each_kernel_tracepoint(locate_fault_tracepoint, NULL);
 if (!fault_tp) { error = -ENOENT; goto release; }
 error = tracepoint_probe_register(fault_tp, observe_fault, NULL);
 if (error) goto release;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-bit-index");
 if (IS_ERR(worker_task)) { error = PTR_ERR(worker_task); goto unregister; }
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 error = failures ? -EINVAL : 0;
unregister:
 tracepoint_probe_unregister(fault_tp, observe_fault, NULL);
 tracepoint_synchronize_unregister();
release:
 if (mapping) vunmap(mapping);
 __free_page(page);
 return error;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: memory bit indices select adjacent words and unmapped pages");
