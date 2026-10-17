// SPDX-License-Identifier: GPL-2.0
/* Native cache operations: absence of changed bytes is not absence of faults. */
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
#include <asm/cpufeature.h>
#include <asm/pgtable.h>
#include <asm/special_insns.h>
#include <asm/processor-flags.h>

#define TRIALS 8
#define WORDS (PAGE_SIZE / sizeof(u64))
#define GUARD 0xa5a5a5a5a5a5a5a5ULL
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static struct tracepoint *fault_tp;
static struct page *page;
static u64 *writable, *readonly;
static void *source;
static unsigned int delivered, active, kind, failures, interrupts, faults, page_faults, successes;
static u64 before;
struct observation {
 u64 output, source_after, alias_after, fault_ax, elapsed_ns;
 unsigned long armed, returned;
 unsigned int fault, guards, fault_entries, pf_error, fault_address_matches;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
 unsigned int fault_cpu, fault_hard, fault_irq;
};
static struct observation obs;
static void locate_fault_tracepoint(struct tracepoint *tp, void *unused)
{
 if (!strcmp(tp->name, "page_fault_kernel")) fault_tp = tp;
}
static void observe_fault(void *unused, unsigned long address, struct pt_regs *regs, unsigned long error_code)
{
 if (!READ_ONCE(active) || raw_smp_processor_id() != 1 || address != (unsigned long)READ_ONCE(source)) return;
 ++obs.fault_entries; obs.pf_error = error_code; obs.fault_address_matches = 1; obs.fault_ax = regs->ax;
 obs.fault_cpu = raw_smp_processor_id(); obs.fault_hard = in_hardirq(); obs.fault_irq = irqs_disabled();
}
static void operate(void)
{
 unsigned int fault = 0, word;
 unsigned long armed, returned;
 u64 output = before, begin;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns(); WRITE_ONCE(active, 1);
#define EXECUTE(instruction) \
 asm volatile("pushfq\n\tpopq %[armed]\n1: " instruction "\n\tjmp 3f\n" \
              "2: movl $1, %[fault]\n3: pushfq\n\tpopq %[returned]\n" _ASM_EXTABLE(1b, 2b) \
              : "+&a"(output), [fault] "+&r"(fault), [armed] "=&r"(armed), [returned] "=&r"(returned), \
                [mem] "+m"(*(u8 *)source) : : "memory", "cc")
 if (kind == 0) EXECUTE("prefetcht0 %[mem]");
 else if (kind == 1) EXECUTE("prefetchnta %[mem]");
 else if (kind == 2) EXECUTE("clflush %[mem]");
 else if (kind == 3) EXECUTE("movb %[mem], %%al");
 else EXECUTE("movb $0x5a, %[mem]");
#undef EXECUTE
 WRITE_ONCE(active, 0); obs.elapsed_ns = ktime_get_ns() - begin;
 obs.output = output; obs.fault = fault; obs.armed = armed; obs.returned = returned;
 /* Inspect only the live page, never the invalid selected address. */
 obs.source_after = READ_ONCE(writable[WORDS - 1]); obs.alias_after = READ_ONCE(readonly[WORDS - 1]);
 for (word = 0; word < WORDS - 1; ++word) obs.guards += READ_ONCE(writable[word]) != GUARD;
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
 unsigned int context, source_slot, trial, cases = 0, word;
 for (context = 0; context < 2; ++context)
  for (kind = 0; kind < 5; ++kind)
   for (source_slot = 0; source_slot < 4; ++source_slot)
    for (trial = 0; trial < TRIALS; ++trial) {
     unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
     unsigned int cpu, pc, timeout = 0, errors, value_errors, flag_errors, fault_errors;
     unsigned int expected_fault = kind >= 2 && (source_slot >= 2 || (kind == 4 && source_slot == 1));
     unsigned int expected_pf = expected_fault && source_slot != 3;
     unsigned int expected_code = kind == 4 ? (source_slot == 1 ? 3 : 2) : 0;
     u64 expected, expected_memory, begin, wait_ns = 0;
     for (word = 0; word < WORDS; ++word) writable[word] = GUARD;
     source = source_slot == 0 ? (u8 *)writable + PAGE_SIZE - 1 :
              source_slot == 1 ? (u8 *)readonly + PAGE_SIZE - 1 :
              source_slot == 2 ? (u8 *)writable + PAGE_SIZE : (void *)0x0100000000000000ULL;
     before = 0xdecafbad12345600ULL + trial;
     expected = kind == 3 && !expected_fault ? (before & ~255ULL) | 0xa5 : before;
     expected_memory = kind == 4 && !expected_fault ? (GUARD & 0x00ffffffffffffffULL) | 0x5a00000000000000ULL : GUARD;
     memset(&obs, 0, sizeof(obs)); delivered = 0;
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
     value_errors = obs.output != expected || obs.source_after != expected_memory || obs.alias_after != expected_memory || obs.guards;
     flag_errors = obs.returned != obs.armed || !!(obs.armed & 512) == context;
     fault_errors = obs.fault != expected_fault || obs.fault_entries != expected_pf ||
                    (expected_pf && (obs.pf_error != expected_code || !obs.fault_address_matches || obs.fault_ax != before ||
                     obs.fault_cpu != cpu || obs.fault_hard != obs.hard || !obs.fault_irq));
     failures += !!(timeout || errors || value_errors || flag_errors || fault_errors);
     faults += obs.fault; page_faults += obs.fault_entries; successes += !obs.fault; ++cases;
     pr_info("PX3_CACHEFAULT_CASE context=%u kind=%u source_slot=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u before=%llu source_address=%llu expected=%llu\n",
             context, kind, source_slot, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled,
             obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after, before, (u64)(unsigned long)source, expected);
     pr_info("PX3_CACHEFAULT_STATE context=%u kind=%u source_slot=%u trial=%u output=%llu armed=%lu returned=%lu fault=%u fault_entries=%u pf_error=%u fault_address_matches=%u fault_ax=%llu fault_cpu=%u fault_hard=%u fault_irq=%u source_after=%llu alias_after=%llu guards=%u\n",
             context, kind, source_slot, trial, obs.output, obs.armed, obs.returned, obs.fault, obs.fault_entries, obs.pf_error,
             obs.fault_address_matches, obs.fault_ax, obs.fault_cpu, obs.fault_hard, obs.fault_irq, obs.source_after, obs.alias_after, obs.guards);
     pr_info("PX3_CACHEFAULT_TAIL context=%u kind=%u source_slot=%u trial=%u value_errors=%u flag_errors=%u fault_errors=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
             context, kind, source_slot, trial, value_errors, flag_errors, fault_errors, obs.elapsed_ns, wait_ns, errors, timeout);
    }
 pr_info("PX3_CACHEFAULT_RESULT cases=%u interrupts=%u faults=%u page_faults=%u successes=%u failures=%u\n",
         cases, interrupts, faults, page_faults, successes, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 pte_t *rw_pte, *ro_pte, *guard_pte;
 unsigned int rw_level, ro_level, guard_level, mapped, same_pfn, rw_write, ro_write, wp, guard_present, setup_errors;
 int error;
 if (!boot_cpu_has(X86_FEATURE_CLFLUSH)) return -EOPNOTSUPP;
 page = alloc_page(GFP_KERNEL | __GFP_ZERO);
 if (!page) return -ENOMEM;
 writable = vmap(&page, 1, VM_MAP, PAGE_KERNEL); readonly = vmap(&page, 1, VM_MAP, PAGE_KERNEL_RO);
 if (!writable || !readonly) { error = -ENOMEM; goto release; }
 rw_pte = lookup_address((unsigned long)writable, &rw_level);
 ro_pte = lookup_address((unsigned long)readonly, &ro_level);
 guard_pte = lookup_address((unsigned long)(writable + WORDS), &guard_level);
 mapped = vmalloc_to_page(writable) == page && vmalloc_to_page(readonly) == page;
 same_pfn = rw_pte && ro_pte && rw_level == PG_LEVEL_4K && ro_level == PG_LEVEL_4K &&
            pte_present(*rw_pte) && pte_present(*ro_pte) && pte_pfn(*rw_pte) == pte_pfn(*ro_pte);
 rw_write = rw_pte && pte_write(*rw_pte); ro_write = ro_pte && pte_write(*ro_pte);
 wp = !!(read_cr0() & X86_CR0_WP); guard_present = guard_pte && pte_present(*guard_pte);
 setup_errors = !mapped || !same_pfn || !rw_write || ro_write || !wp || guard_present;
 pr_info("PX3_CACHEFAULT_SETUP online_cpus=%u forms=5 sources=4 trials=%u clflush_supported=%u mapped=%u same_pfn=%u rw_writable=%u ro_writable=%u cr0_wp=%u guard_present=%u page_size=%lu setup_errors=%u\n",
         num_online_cpus(), TRIALS, boot_cpu_has(X86_FEATURE_CLFLUSH), mapped, same_pfn, rw_write, ro_write, wp, guard_present, PAGE_SIZE, setup_errors);
 if (setup_errors) { error = -EINVAL; goto release; }
 for_each_kernel_tracepoint(locate_fault_tracepoint, NULL);
 if (!fault_tp) { error = -ENOENT; goto release; }
 error = tracepoint_probe_register(fault_tp, observe_fault, NULL);
 if (error) goto release;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-cachefault");
 if (IS_ERR(worker_task)) { error = PTR_ERR(worker_task); goto unregister; }
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 error = failures ? -EINVAL : 0;
unregister:
 tracepoint_probe_unregister(fault_tp, observe_fault, NULL); tracepoint_synchronize_unregister();
release:
 if (readonly) vunmap(readonly);
 if (writable) vunmap(writable);
 __free_page(page);
 return error;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: prefetch/flush address faults and readonly permissions");
