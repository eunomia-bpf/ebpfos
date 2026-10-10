// SPDX-License-Identifier: GPL-2.0
/* Native load conversion: the exception continuation is part of the result. */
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
#include <asm/cpufeature.h>

#define ARITHMETIC 0x8d5UL
#define WORDS (PAGE_SIZE / sizeof(u64))
#define GUARD 0xa5a5a5a5a5a5a5a5ULL
#define SOURCE 0x0123456789abcdefULL
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static struct tracepoint *fault_tp;
static struct page *page;
static u64 *mapping;
static void *source;
static unsigned int delivered, active, width, kind, failures, interrupts, faults, successes, differences;
static u64 before;
static unsigned long initial_arithmetic;
struct observation {
 u64 output, source_after, elapsed_ns;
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
 if (!READ_ONCE(active) || raw_smp_processor_id() != 1 || address != (unsigned long)(mapping + WORDS)) return;
 ++obs.fault_entries; obs.pf_error = error_code; obs.fault_address_matches = 1;
 obs.fault_cpu = raw_smp_processor_id(); obs.fault_hard = in_hardirq(); obs.fault_irq = irqs_disabled();
}
static void operate(void)
{
 unsigned int fault = 0, word;
 unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800), armed, returned;
 u64 output = before, begin;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns(); WRITE_ONCE(active, 1);
 /* MOV and BSWAP preserve flags. The only difference is where a failed
  * load resumes. Normal operands bind after the clock, not across a call. */
#define EXECUTE(instruction, type) \
 asm volatile("addb $127, %%al\n\tsahf\n\tpushfq\n\tpopq %[armed]\n\t" \
              instruction "\n\tpushfq\n\tpopq %[returned]\n" _ASM_EXTABLE(1b, 2b) \
              : [output] "+&r"(output), [fault] "+&r"(fault), "+&a"(seed), \
                [armed] "=&r"(armed), [returned] "=&r"(returned) \
              : [mem] "m"(*(type *)source) : "memory", "cc")
#define NATIVE(suffix, part) \
 "1: movbe" suffix " %[mem], %" part "[output]\n\tjmp 3f\n" \
 "2: movl $1, %[fault]\n3:"
#define CONVERT_ALWAYS(suffix, part) \
 "1: mov" suffix " %[mem], %" part "[output]\n\tjmp 4f\n" \
 "2: movl $1, %[fault]\n4: bswap" suffix " %" part "[output]\n3:"
#define CONVERT_SUCCESS(suffix, part) \
 "1: mov" suffix " %[mem], %" part "[output]\n\tbswap" suffix " %" part "[output]\n\tjmp 3f\n" \
 "2: movl $1, %[fault]\n3:"
 if (width == 8) {
  if (kind == 0) EXECUTE(NATIVE("q", ""), u64);
  else if (kind == 1) EXECUTE(CONVERT_ALWAYS("q", ""), u64);
  else EXECUTE(CONVERT_SUCCESS("q", ""), u64);
 } else {
  if (kind == 0) EXECUTE(NATIVE("l", "k"), u32);
  else if (kind == 1) EXECUTE(CONVERT_ALWAYS("l", "k"), u32);
  else EXECUTE(CONVERT_SUCCESS("l", "k"), u32);
 }
#undef EXECUTE
#undef NATIVE
#undef CONVERT_ALWAYS
#undef CONVERT_SUCCESS
 WRITE_ONCE(active, 0); obs.elapsed_ns = ktime_get_ns() - begin;
 obs.output = output; obs.fault = fault; obs.armed = armed; obs.returned = returned;
 /* Read only the allocated page, including after a straddling fault. */
 obs.source_after = READ_ONCE(mapping[WORDS - 1]);
 for (word = 0; word < WORDS - 1; ++word) obs.guards += READ_ONCE(mapping[word]) != GUARD;
 obs.cpu_after = raw_smp_processor_id(); obs.pc_after = preempt_count();
 obs.hard_after = in_hardirq(); obs.irq_after = irqs_disabled(); obs.pf_after = pagefault_disabled();
}
static enum hrtimer_restart tick(struct hrtimer *unused)
{
 operate(); ++interrupts; smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}
static u64 swap_value(u64 value)
{
 return width == 4 ? (u64)swab32((u32)value) : swab64(value);
}
static int worker(void *unused)
{
 static const u64 patterns[] = {0, 0xdecafbad12345678ULL, 0x0123456789abcdefULL, 0x12212112ULL};
 unsigned int context, source_slot, pattern, flag_slot, cases = 0, word;
 for (word = 0; word < WORDS; ++word) mapping[word] = GUARD;
 mapping[WORDS - 1] = SOURCE;
 for (context = 0; context < 2; ++context)
  for (width = 4; width <= 8; width += 4)
   for (source_slot = 0; source_slot < 3; ++source_slot)
    for (pattern = 0; pattern < ARRAY_SIZE(patterns); ++pattern)
     for (flag_slot = 0; flag_slot < 2; ++flag_slot)
      for (kind = 0; kind < 3; ++kind) {
       unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
       unsigned int cpu, pc, timeout = 0, errors, value_errors, flag_errors, fault_errors;
       unsigned int expected_fault = source_slot != 0;
       unsigned long offset = PAGE_SIZE - (source_slot == 0 ? width : source_slot == 1 ? 0 : width / 2);
       u64 expected, begin, wait_ns = 0, loaded = width == 4 ? SOURCE >> 32 : SOURCE;
       before = patterns[pattern]; initial_arithmetic = flag_slot ? ARITHMETIC : 0;
       source = (u8 *)mapping + offset;
       expected = expected_fault ? (kind == 1 ? swap_value(before) : before) : swap_value(loaded);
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
       value_errors = obs.output != expected || obs.source_after != SOURCE || obs.guards;
       flag_errors = (obs.armed & ARITHMETIC) != initial_arithmetic || obs.returned != obs.armed ||
                     !!(obs.armed & 512) == context;
       fault_errors = obs.fault != expected_fault || obs.fault_entries != expected_fault ||
                      (expected_fault && (obs.pf_error || !obs.fault_address_matches || obs.fault_cpu != cpu ||
                       obs.fault_hard != obs.hard || !obs.fault_irq));
       failures += !!(timeout || errors || value_errors || flag_errors || fault_errors);
       faults += obs.fault; successes += !obs.fault;
       differences += kind == 1 && expected_fault && obs.output != before; ++cases;
       pr_info("PX3_MOVBE_CASE context=%u width=%u source_slot=%u pattern=%u flag_slot=%u kind=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u before=%llu source_value=%llu source_offset=%lu initial_arithmetic=%lu expected=%llu\n",
               context, width, source_slot, pattern, flag_slot, kind, cpu, pc, obs.cpu, obs.pc, obs.hard,
               obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
               obs.pf_after, before, SOURCE, offset, initial_arithmetic, expected);
       pr_info("PX3_MOVBE_STATE context=%u width=%u source_slot=%u pattern=%u flag_slot=%u kind=%u output=%llu armed=%lu returned=%lu fault=%u fault_entries=%u pf_error=%u fault_address_matches=%u fault_cpu=%u fault_hard=%u fault_irq=%u source_after=%llu guards=%u\n",
               context, width, source_slot, pattern, flag_slot, kind, obs.output, obs.armed, obs.returned,
               obs.fault, obs.fault_entries, obs.pf_error, obs.fault_address_matches, obs.fault_cpu,
               obs.fault_hard, obs.fault_irq, obs.source_after, obs.guards);
       pr_info("PX3_MOVBE_TAIL context=%u width=%u source_slot=%u pattern=%u flag_slot=%u kind=%u value_errors=%u flag_errors=%u fault_errors=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
               context, width, source_slot, pattern, flag_slot, kind, value_errors, flag_errors, fault_errors,
               obs.elapsed_ns, wait_ns, errors, timeout);
      }
 pr_info("PX3_MOVBE_RESULT cases=%u interrupts=%u faults=%u successes=%u unsafe_differences=%u failures=%u\n",
         cases, interrupts, faults, successes, differences, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 pte_t *base_pte, *guard_pte;
 unsigned int base_level, guard_level, mapped, guard_present, setup_errors;
 int error;
 if (!boot_cpu_has(X86_FEATURE_MOVBE)) return -EOPNOTSUPP;
 page = alloc_page(GFP_KERNEL | __GFP_ZERO);
 if (!page) return -ENOMEM;
 mapping = vmap(&page, 1, VM_MAP, PAGE_KERNEL);
 if (!mapping) { error = -ENOMEM; goto release; }
 base_pte = lookup_address((unsigned long)(mapping + WORDS - 1), &base_level);
 guard_pte = lookup_address((unsigned long)(mapping + WORDS), &guard_level);
 mapped = base_pte && base_level == PG_LEVEL_4K && pte_present(*base_pte) && pte_write(*base_pte) &&
          vmalloc_to_page(mapping) == page;
 guard_present = guard_pte && pte_present(*guard_pte);
 setup_errors = !mapped || guard_present;
 pr_info("PX3_MOVBE_SETUP online_cpus=%u forms=3 patterns=4 flag_states=2 source_slots=3 movbe_supported=%u mapped=%u guard_present=%u page_size=%lu setup_errors=%u\n",
         num_online_cpus(), boot_cpu_has(X86_FEATURE_MOVBE), mapped, guard_present, PAGE_SIZE, setup_errors);
 if (setup_errors) { error = -EINVAL; goto release; }
 for_each_kernel_tracepoint(locate_fault_tracepoint, NULL);
 if (!fault_tp) { error = -ENOENT; goto release; }
 error = tracepoint_probe_register(fault_tp, observe_fault, NULL);
 if (error) goto release;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-movbe");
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
MODULE_DESCRIPTION("Prototype: MOVBE versus faulting MOV and byte swap continuations");
