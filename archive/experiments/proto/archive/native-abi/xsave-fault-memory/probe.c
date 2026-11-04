// SPDX-License-Identifier: GPL-2.0
/* Native XSAVE64 destination effects. Never restore these diagnostic images. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/vmalloc.h>
#include <linux/mm.h>
#include <linux/uaccess.h>
#include <asm/cpufeature.h>
#include <asm/fpu/api.h>
#include <asm/msr.h>
#include <asm/asm.h>
#include <asm/extable.h>

#define TRIALS 8
#define CANARY 0xa5
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, dirty, layout, slot, cases, failures, interrupts, gp_cases, pf_cases, successes;
static const u64 masks[5] = {0, 1, 3, 7, 0x8000000000000007ULL};
static unsigned char *page;
static u64 xcr0, supported_mask, pattern[2], caller_after[2];
static unsigned int enabled_size, avx_offset, avx_size;
struct observation {
 u64 cr4_before, cr4_after, xcr0_before, xcr0_after;
 u64 ax_input, dx_input, ax_after, dx_after, address, address_after, armed, returned, elapsed_ns;
 u64 xmm_before[2], xmm_after[2];
 unsigned int fault, cpu, pc, hard, irq_disabled, pf_disabled, window_irq, usable;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after, usable_after;
};
static struct observation obs;
static void operate(void)
{
 unsigned long irq_flags;
 u64 begin, ax = (u32)masks[slot], dx = masks[slot] >> 32;
 unsigned int fault = 0, low, high;
 unsigned char *address = page + (layout == 0 ? 0 : layout == 1 ? 1 : layout == 2 ? PAGE_SIZE - 576 : PAGE_SIZE);
 if (dirty) { ax |= 0xdecafbad00000000ULL; dx |= 0x8765432100000000ULL; }
 obs.ax_input = ax; obs.dx_input = dx; obs.address = (u64)address;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled(); obs.usable = irq_fpu_usable();
 local_irq_save(irq_flags); obs.window_irq = irqs_disabled();
 obs.cr4_before = native_read_cr4();
 asm volatile("xgetbv" : "=a"(low), "=d"(high) : "c"(0));
 obs.xcr0_before = ((u64)high << 32) | low;
 begin = ktime_get_ns();
 /* The worker owns this FPU scope. The timer only samples it; it performs
  * no begin/end, register load or XRSTOR. Its read-only observation is not
  * a generic interrupt-side FPU API. Capture registers before C resumes. */
 asm volatile("movdqu %%xmm0, %[xmm_before]\n\t"
              "movq %[ax_input], %%rax\n\tmovq %[dx_input], %%rdx\n\tmovq %[address], %%rsi\n\t"
              "pushfq\n\tpopq %[armed]\n\t1: xsave64 (%%rsi)\n\tjmp 3f\n\t"
              "2: movl $1, %[fault]\n\t3: pushfq\n\tpopq %[returned]\n\t"
              "movq %%rax, %[ax_after]\n\tmovq %%rdx, %[dx_after]\n\tmovq %%rsi, %[address_after]\n\t"
              "movdqu %%xmm0, %[xmm_after]\n\t"
              _ASM_EXTABLE_TYPE(1b, 2b, EX_TYPE_FAULT)
              : [fault] "+&r"(fault), [ax_after] "=m"(obs.ax_after), [dx_after] "=m"(obs.dx_after),
                [address_after] "=m"(obs.address_after), [armed] "=m"(obs.armed), [returned] "=m"(obs.returned),
                [xmm_before] "=m"(obs.xmm_before), [xmm_after] "=m"(obs.xmm_after)
              : [ax_input] "r"(ax), [dx_input] "r"(dx), [address] "r"(address)
              : "rax", "rdx", "rsi", "memory", "cc");
 obs.elapsed_ns = ktime_get_ns() - begin; obs.fault = fault;
 obs.cr4_after = native_read_cr4();
 asm volatile("xgetbv" : "=a"(low), "=d"(high) : "c"(0));
 obs.xcr0_after = ((u64)high << 32) | low;
 local_irq_restore(irq_flags);
 obs.cpu_after = raw_smp_processor_id(); obs.pc_after = preempt_count();
 obs.hard_after = in_hardirq(); obs.irq_after = irqs_disabled(); obs.pf_after = pagefault_disabled(); obs.usable_after = irq_fpu_usable();
}
static enum hrtimer_restart tick(struct hrtimer *unused)
{
 operate(); ++interrupts; smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}
static int worker(void *unused)
{
 unsigned int context, trial;
 for (context = 0; context < 2; ++context)
  for (dirty = 0; dirty < 2; ++dirty)
   for (layout = 0; layout < 4; ++layout)
    for (slot = 0; slot < 5; ++slot)
     for (trial = 0; trial < TRIALS; ++trial) {
      unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
      unsigned int cpu, pc, timeout = 0, errors, value_errors, flag_errors, i, chunk;
      unsigned int offset = layout == 0 ? 0 : layout == 1 ? 1 : layout == 2 ? PAGE_SIZE - 576 : PAGE_SIZE;
      unsigned int changed = 0, legacy_changed = 0, header_changed = 0, avx_changed = 0, outside_changed = 0;
      unsigned int first = PAGE_SIZE, last = PAGE_SIZE;
      unsigned char bitmap[PAGE_SIZE / 8] = {0};
      u64 begin, wait_ns = 0, saved0 = 0, saved1 = 0, header = 0;
      unsigned int header_mapped = offset + 520 <= PAGE_SIZE, xmm_mapped = offset + 176 <= PAGE_SIZE;
      unsigned int vector = layout == 1 ? 13 : layout == 3 || (layout == 2 && (masks[slot] & 4)) ? 14 : 0;
      memset(&obs, 0, sizeof(obs)); memset(page, CANARY, PAGE_SIZE); delivered = 0;
      pattern[0] = 0x1122334455667788ULL ^ ((u64)trial << 48);
      pattern[1] = 0x99aabbccddeeff00ULL ^ ((u64)trial << 48);
      preempt_disable(); cpu = raw_smp_processor_id();
      kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR);
      asm volatile("movdqu %0, %%xmm0" :: "m"(pattern) : "memory");
      pc = preempt_count();
      if (context) {
       begin = ktime_get_ns(); hrtimer_start(&timer, ns_to_ktime(500000), HRTIMER_MODE_REL_PINNED_HARD);
       while (!smp_load_acquire(&delivered) && ktime_get_ns() - begin < 1000000000ULL) cpu_relax();
       wait_ns = ktime_get_ns() - begin; timeout = !smp_load_acquire(&delivered);
      } else operate();
      asm volatile("movdqu %%xmm0, %0" : "=m"(caller_after) :: "memory");
      errors = cpu != 1 || cpu != raw_smp_processor_id() || pc != preempt_count() || irqs_disabled() != original_irq;
      kernel_fpu_end(); preempt_enable();
      if (context) hrtimer_cancel(&timer);
      errors += preempt_count() != original_pc || irqs_disabled() != original_irq || pagefault_disabled() != original_pf;
      errors += obs.cpu != cpu || obs.cpu_after != obs.cpu || obs.pc_after != obs.pc ||
                obs.hard_after != obs.hard || obs.irq_after != obs.irq_disabled || obs.pf_after != obs.pf_disabled ||
                !obs.window_irq || obs.usable || obs.usable_after;
      errors += context ? (!obs.hard || !obs.irq_disabled) : (obs.hard || obs.irq_disabled != original_irq || obs.pc != pc);
      for (i = 0; i < PAGE_SIZE; ++i) if (page[i] != CANARY) {
       bitmap[i / 8] |= 1U << (i % 8); ++changed;
       if (first == PAGE_SIZE) first = i;
       last = i;
       if (i < offset) ++outside_changed;
       else if (i < offset + 512) ++legacy_changed;
       else if (i < offset + 576) ++header_changed;
       else if (i < offset + enabled_size) ++avx_changed;
       else ++outside_changed;
      }
      if (header_mapped) memcpy(&header, page + offset + 512, sizeof(header));
      if (xmm_mapped) { memcpy(&saved0, page + offset + 160, 8); memcpy(&saved1, page + offset + 168, 8); }
      value_errors = obs.cr4_after != obs.cr4_before || obs.xcr0_before != xcr0 || obs.xcr0_after != xcr0 ||
                     obs.address_after != obs.address || obs.dx_after != obs.dx_input ||
                     obs.fault != !!vector || obs.ax_after != (vector ? vector : obs.ax_input) || outside_changed;
      for (i = 0; i < 2; ++i) value_errors += obs.xmm_before[i] != pattern[i] || obs.xmm_after[i] != pattern[i] || caller_after[i] != pattern[i];
      if (!vector && (masks[slot] & 2)) value_errors += saved0 != pattern[0] || saved1 != pattern[1];
      if (layout == 1 || layout == 3) value_errors += changed != 0;
      flag_errors = obs.armed != obs.returned || (obs.armed & 512);
      failures += !!(timeout || errors || value_errors || flag_errors);
      gp_cases += vector == 13 && obs.fault; pf_cases += vector == 14 && obs.fault; successes += !obs.fault; ++cases;
      pr_info("PX3_XSAVE_CASE dirty=%u context=%u layout=%u slot=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u window_irq=%u usable=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u usable_after=%u\n",
              dirty, context, layout, slot, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled, obs.window_irq, obs.usable,
              obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after, obs.usable_after);
      pr_info("PX3_XSAVE_STATE dirty=%u context=%u layout=%u slot=%u trial=%u mask=%llu ax_input=%llu dx_input=%llu ax_after=%llu dx_after=%llu address=%llu address_after=%llu fault=%u offset=%u\n",
              dirty, context, layout, slot, trial, masks[slot], obs.ax_input, obs.dx_input, obs.ax_after, obs.dx_after, obs.address, obs.address_after, obs.fault, offset);
      pr_info("PX3_XSAVE_MEMORY dirty=%u context=%u layout=%u slot=%u trial=%u changed=%u first=%u last=%u legacy_changed=%u header_changed=%u avx_changed=%u outside_changed=%u header_mapped=%u xmm_mapped=%u header=%llu saved0=%llu saved1=%llu pattern0=%llu pattern1=%llu\n",
              dirty, context, layout, slot, trial, changed, first, last, legacy_changed, header_changed, avx_changed, outside_changed, header_mapped, xmm_mapped, header, saved0, saved1, pattern[0], pattern[1]);
      pr_info("PX3_XSAVE_TAIL dirty=%u context=%u layout=%u slot=%u trial=%u xmm_before0=%llu xmm_before1=%llu xmm_after0=%llu xmm_after1=%llu caller_after0=%llu caller_after1=%llu\n",
              dirty, context, layout, slot, trial, obs.xmm_before[0], obs.xmm_before[1], obs.xmm_after[0], obs.xmm_after[1], caller_after[0], caller_after[1]);
      pr_info("PX3_XSAVE_CHECK dirty=%u context=%u layout=%u slot=%u trial=%u xcr0_before=%llu xcr0_after=%llu cr4_before=%llu cr4_after=%llu armed=%llu returned=%llu value_errors=%u flag_errors=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
              dirty, context, layout, slot, trial, obs.xcr0_before, obs.xcr0_after, obs.cr4_before, obs.cr4_after, obs.armed, obs.returned, value_errors, flag_errors, obs.elapsed_ns, wait_ns, errors, timeout);
      for (chunk = 0; chunk < 8; ++chunk)
       pr_info("PX3_XSAVE_BYTES dirty=%u context=%u layout=%u slot=%u trial=%u chunk=%u bits=%*phN\n", dirty, context, layout, slot, trial, chunk, 64, bitmap + chunk * 64);
     }
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 struct task_struct *task;
 unsigned int a, b, c, d, supported = boot_cpu_has(X86_FEATURE_XSAVE), enabled = !!(native_read_cr4() & X86_CR4_OSXSAVE);
 cpuid_count(0xd, 0, &a, &b, &c, &d); supported_mask = ((u64)d << 32) | a; enabled_size = b;
 cpuid_count(0xd, 2, &a, &b, &c, &d); avx_size = a; avx_offset = b;
 if (!supported || !enabled || num_online_cpus() != 4 || PAGE_SIZE != 4096 || enabled_size > PAGE_SIZE || avx_offset != 576) return -EOPNOTSUPP;
 asm volatile("xgetbv" : "=a"(a), "=d"(d) : "c"(0)); xcr0 = ((u64)d << 32) | a;
 if (xcr0 != 7 || supported_mask & (1ULL << 63)) return -EOPNOTSUPP;
 page = vmalloc(PAGE_SIZE); if (!page) return -ENOMEM;
 if ((u64)page % PAGE_SIZE || !vmalloc_to_page(page) || vmalloc_to_page(page + PAGE_SIZE)) { vfree(page); return -EINVAL; }
 pr_info("PX3_XSAVE_SETUP online_cpus=%u dirty_modes=2 layouts=4 slots=5 trials=%u supported=%u enabled=%u supported_mask=%llu xcr0=%llu enabled_size=%u avx_offset=%u avx_size=%u page_size=%lu page_base=%llu guard_unmapped=1 setup_errors=0\n",
         num_online_cpus(), TRIALS, supported, enabled, supported_mask, xcr0, enabled_size, avx_offset, avx_size, PAGE_SIZE, (u64)page);
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 task = kthread_create(worker, NULL, "px3-xsave");
 if (IS_ERR(task)) { vfree(page); return PTR_ERR(task); }
 kthread_bind(task, 1); wake_up_process(task); wait_for_completion(&done); kthread_stop(task); vfree(page);
 pr_info("PX3_XSAVE_RESULT cases=%u interrupts=%u gp_cases=%u pf_cases=%u successes=%u failures=%u\n", cases, interrupts, gp_cases, pf_cases, successes, failures);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: XSAVE64 alignment, selected span and partial fault writes");
