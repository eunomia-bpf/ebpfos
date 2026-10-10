// SPDX-License-Identifier: GPL-2.0
/* Native XRSTOR64 standard versus compacted header semantics; always restore the valid original in asm. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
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
static DECLARE_COMPLETION(done);
static unsigned int layout, variant, slot, cases, failures, pf_cases, gp_cases, successes;
static const u64 masks[3] = {2, 4, 7};
static const unsigned int prefixes[3] = {832, 576, 640};
static const u64 headers[7] = {0, 0, 0, 7, 4, 0, 4};
static const u64 formats[7] = {0, BIT_ULL(63) | 3, BIT_ULL(63) | 7, BIT_ULL(63) | 7, BIT_ULL(63) | 4, BIT_ULL(63), BIT_ULL(63) | 3};
static const u32 baseline_mxcsr = 0x5f80;
static unsigned char *original, *prepared, *page;
static u64 xcr0, supported_mask, pattern[4], replacement[4], caller_after[4];
static unsigned int enabled_size, avx_offset, avx_size, compacted_supported;
struct observation {
 u64 cr4_before, cr4_after, xcr0_before, xcr0_after;
 u64 ax_input, dx_input, ax_after, dx_after, address, address_after, armed, returned, elapsed_ns;
 u64 cr2_before, cr2_after;
 u64 ymm_before[4], ymm_after[4], ymm_restored[4];
 u32 mxcsr_before, mxcsr_after, mxcsr_restored;
 unsigned int fault, cpu, pc, hard, irq_disabled, pf_disabled, window_irq, usable;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after, usable_after;
};
static struct observation obs;
static void operate(void)
{
 unsigned long irq_flags;
 u64 begin, ax = (u32)masks[slot], dx = masks[slot] >> 32;
 unsigned int fault = 0, low, high;
 unsigned char *address = page + (layout == 0 ? 0 : PAGE_SIZE - prefixes[layout]);
 obs.ax_input = ax; obs.dx_input = dx; obs.address = (u64)address;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled(); obs.usable = irq_fpu_usable();
 local_irq_save(irq_flags); obs.window_irq = irqs_disabled();
 obs.cr4_before = native_read_cr4();
 asm volatile("xgetbv" : "=a"(low), "=d"(high) : "c"(0));
 obs.xcr0_before = ((u64)high << 32) | low;
 begin = ktime_get_ns();
 /* C cannot observe the attempted FPU state. The original image is a full
  * XSAVE64 into zeroed, aligned, mapped memory in this same ownership scope. */
 asm volatile("movq %%cr2, %%r11\n\tmovq %%r11, %[cr2_before]\n\t"
              "vmovdqu %%ymm0, %[ymm_before]\n\tstmxcsr %[mxcsr_before]\n\t"
              "movq %[ax_input], %%rax\n\tmovq %[dx_input], %%rdx\n\tmovq %[address], %%rsi\n\t"
              "pushfq\n\tpopq %[armed]\n\t1: xrstor64 (%%rsi)\n\tjmp 3f\n\t"
              "2: movl $1, %[fault]\n\t3: pushfq\n\tpopq %[returned]\n\t"
              "movq %%cr2, %%r11\n\tmovq %%r11, %[cr2_after]\n\t"
              "movq %%rax, %[ax_after]\n\tmovq %%rdx, %[dx_after]\n\tmovq %%rsi, %[address_after]\n\t"
              "vmovdqu %%ymm0, %[ymm_after]\n\tstmxcsr %[mxcsr_after]\n\t"
              "movl $7, %%eax\n\txorl %%edx, %%edx\n\txrstor64 (%[original])\n\t"
              "vmovdqu %%ymm0, %[ymm_restored]\n\tstmxcsr %[mxcsr_restored]\n\t"
              _ASM_EXTABLE_TYPE(1b, 2b, EX_TYPE_FAULT)
              : [cr2_before] "=m"(obs.cr2_before), [cr2_after] "=m"(obs.cr2_after), [fault] "+&r"(fault), [ax_after] "=m"(obs.ax_after), [dx_after] "=m"(obs.dx_after),
                [address_after] "=m"(obs.address_after), [armed] "=m"(obs.armed), [returned] "=m"(obs.returned),
                [ymm_before] "=m"(obs.ymm_before), [ymm_after] "=m"(obs.ymm_after), [ymm_restored] "=m"(obs.ymm_restored),
                [mxcsr_before] "=m"(obs.mxcsr_before), [mxcsr_after] "=m"(obs.mxcsr_after), [mxcsr_restored] "=m"(obs.mxcsr_restored)
              : [ax_input] "r"(ax), [dx_input] "r"(dx), [address] "r"(address), [original] "r"(original)
              : "rax", "rdx", "rsi", "r11", "memory", "cc");
 obs.elapsed_ns = ktime_get_ns() - begin; obs.fault = fault;
 obs.cr4_after = native_read_cr4();
 asm volatile("xgetbv" : "=a"(low), "=d"(high) : "c"(0));
 obs.xcr0_after = ((u64)high << 32) | low;
 local_irq_restore(irq_flags);
 obs.cpu_after = raw_smp_processor_id(); obs.pc_after = preempt_count();
 obs.hard_after = in_hardirq(); obs.irq_after = irqs_disabled(); obs.pf_after = pagefault_disabled(); obs.usable_after = irq_fpu_usable();
}
static int worker(void *unused)
{
 unsigned int trial;
 for (layout = 0; layout < 3; ++layout)
  for (variant = 0; variant < 7; ++variant)
   for (slot = 0; slot < 3; ++slot)
    for (trial = 0; trial < TRIALS; ++trial) {
     unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
     unsigned int cpu, pc, errors, value_errors, flag_errors, i, mxcsr = 0x3f80, caller_mxcsr, memory_changed = 0;
     unsigned int offset = layout == 0 ? 0 : PAGE_SIZE - prefixes[layout];
     unsigned int copied = prefixes[layout];
     u64 original_header, expected[4];
     static const u64 seed[4] = {0x1122334455667788ULL, 0x99aabbccddeeff00ULL,
                               0x5162738495a6b7c8ULL, 0xd9eafb0c1d2e3f40ULL};
     static const u64 other[4] = {0x2132435465768798ULL, 0x89bacbdcedfe0f10ULL,
                                0x61728394a5b6c7d8ULL, 0xc9daebfc0d1e2f30ULL};
     memset(&obs, 0, sizeof(obs)); memset(original, 0, PAGE_SIZE); memset(page, 0xa5, PAGE_SIZE);
     for (i = 0; i < 4; ++i) { pattern[i] = seed[i] ^ ((u64)trial << 48); replacement[i] = other[i] ^ ((u64)trial << 48); }
     preempt_disable(); cpu = raw_smp_processor_id();
     kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR);
     asm volatile("ldmxcsr %2\n\tvmovdqu %0, %%ymm0\n\txsave64 (%1)" :: "m"(pattern), "r"(original), "m"(baseline_mxcsr), "a"(7), "d"(0) : "memory");
     memcpy(&original_header, original + 512, 8); memcpy(prepared, original, PAGE_SIZE);
     memcpy(prepared + 512, &headers[variant], 8); memcpy(prepared + 520, &formats[variant], 8); memcpy(prepared + 24, &mxcsr, 4);
     memcpy(prepared + 160, replacement, 16); memcpy(prepared + 576, replacement + 2, 16);
     if (copied) memcpy(page + offset, prepared, copied);
     pc = preempt_count(); operate();
     asm volatile("vmovdqu %%ymm0, %0\n\tstmxcsr %1" : "=m"(caller_after), "=m"(caller_mxcsr) :: "memory");
     errors = cpu != 1 || cpu != raw_smp_processor_id() || pc != preempt_count() || irqs_disabled() != original_irq;
     kernel_fpu_end(); preempt_enable();
     errors += preempt_count() != original_pc || irqs_disabled() != original_irq || pagefault_disabled() != original_pf;
     errors += obs.cpu != cpu || obs.cpu_after != obs.cpu || obs.pc_after != obs.pc ||
               obs.hard_after != obs.hard || obs.irq_after != obs.irq_disabled || obs.pf_after != obs.pf_disabled ||
               !obs.window_irq || obs.usable || obs.usable_after || obs.hard || obs.irq_disabled != original_irq || obs.pc != pc;
     value_errors = obs.cr4_after != obs.cr4_before || obs.xcr0_before != xcr0 || obs.xcr0_after != xcr0 ||
                    obs.address_after != obs.address || obs.dx_after != obs.dx_input ||
                    (obs.fault ? obs.ax_after != 13 && obs.ax_after != 14 : obs.ax_after != obs.ax_input) ||
                    obs.mxcsr_before != baseline_mxcsr || obs.mxcsr_restored != obs.mxcsr_before || caller_mxcsr != obs.mxcsr_before;
     /* Fault address and partial register effects are observations, not a
      * predicted ordering or transactional-restore assertion. */
     value_errors += obs.fault && obs.ax_after == 14 ? obs.cr2_after < (u64)page + PAGE_SIZE || obs.cr2_after >= (u64)page + 2 * PAGE_SIZE : obs.cr2_after != obs.cr2_before;
     for (i = 0; i < 4; ++i) {
      unsigned int bit = i < 2 ? 2 : 4;
      value_errors += obs.ymm_before[i] != pattern[i] || obs.ymm_restored[i] != pattern[i] || caller_after[i] != pattern[i];
      expected[i] = !(masks[slot] & bit) ? pattern[i] : headers[variant] & bit ? replacement[i] : 0;
      if (!obs.fault) value_errors += obs.ymm_after[i] != expected[i];
     }
     if (!obs.fault) {
      unsigned int expected_mxcsr = !formats[variant] ? mxcsr : !(masks[slot] & 2) ? baseline_mxcsr : headers[variant] & 2 ? mxcsr : 0x1f80;
      value_errors += obs.mxcsr_after != expected_mxcsr;
     }
     for (i = 0; i < PAGE_SIZE; ++i) {
      unsigned char want = i >= offset && i < offset + copied ? prepared[i - offset] : 0xa5;
      memory_changed += page[i] != want;
     }
     value_errors += !!memory_changed; flag_errors = obs.armed != obs.returned || (obs.armed & 512);
     failures += !!(errors || value_errors || flag_errors); pf_cases += obs.fault && obs.ax_after == 14; gp_cases += obs.fault && obs.ax_after == 13; successes += !obs.fault; ++cases;
     pr_info("PX3_RESTORE_COMPACT_CASE layout=%u variant=%u slot=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u window_irq=%u usable=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u usable_after=%u\n",
             layout, variant, slot, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled, obs.window_irq, obs.usable,
             obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after, obs.usable_after);
     pr_info("PX3_RESTORE_COMPACT_STATE layout=%u variant=%u slot=%u trial=%u mask=%llu ax_input=%llu dx_input=%llu ax_after=%llu dx_after=%llu address=%llu address_after=%llu fault=%u offset=%u copied=%u prepared_header=%llu prepared_format=%llu original_header=%llu\n",
             layout, variant, slot, trial, masks[slot], obs.ax_input, obs.dx_input, obs.ax_after, obs.dx_after, obs.address, obs.address_after, obs.fault, offset, copied, headers[variant], formats[variant], original_header);
     pr_info("PX3_RESTORE_COMPACT_FAULT layout=%u variant=%u slot=%u trial=%u cr2_before=%llu cr2_after=%llu fault_offset=%lld guard_delta=%lld\n",
             layout, variant, slot, trial, obs.cr2_before, obs.cr2_after, obs.fault && obs.ax_after == 14 ? (s64)(obs.cr2_after - obs.address) : 0LL, obs.fault && obs.ax_after == 14 ? (s64)(obs.cr2_after - (u64)page - PAGE_SIZE) : 0LL);
     pr_info("PX3_RESTORE_COMPACT_BEFORE layout=%u variant=%u slot=%u trial=%u pattern0=%llu pattern1=%llu pattern2=%llu pattern3=%llu before0=%llu before1=%llu before2=%llu before3=%llu\n",
             layout, variant, slot, trial, pattern[0], pattern[1], pattern[2], pattern[3], obs.ymm_before[0], obs.ymm_before[1], obs.ymm_before[2], obs.ymm_before[3]);
     pr_info("PX3_RESTORE_COMPACT_AFTER layout=%u variant=%u slot=%u trial=%u replacement0=%llu replacement1=%llu replacement2=%llu replacement3=%llu after0=%llu after1=%llu after2=%llu after3=%llu\n",
             layout, variant, slot, trial, replacement[0], replacement[1], replacement[2], replacement[3], obs.ymm_after[0], obs.ymm_after[1], obs.ymm_after[2], obs.ymm_after[3]);
     pr_info("PX3_RESTORE_COMPACT_TAIL layout=%u variant=%u slot=%u trial=%u restored0=%llu restored1=%llu restored2=%llu restored3=%llu caller0=%llu caller1=%llu caller2=%llu caller3=%llu\n",
             layout, variant, slot, trial, obs.ymm_restored[0], obs.ymm_restored[1], obs.ymm_restored[2], obs.ymm_restored[3], caller_after[0], caller_after[1], caller_after[2], caller_after[3]);
     pr_info("PX3_RESTORE_COMPACT_CHECK layout=%u variant=%u slot=%u trial=%u mxcsr_before=%u mxcsr_after=%u mxcsr_restored=%u caller_mxcsr=%u memory_changed=%u xcr0_before=%llu xcr0_after=%llu cr4_before=%llu cr4_after=%llu armed=%llu returned=%llu value_errors=%u flag_errors=%u elapsed_ns=%llu context_errors=%u\n",
             layout, variant, slot, trial, obs.mxcsr_before, obs.mxcsr_after, obs.mxcsr_restored, caller_mxcsr, memory_changed, obs.xcr0_before, obs.xcr0_after, obs.cr4_before, obs.cr4_after, obs.armed, obs.returned, value_errors, flag_errors, obs.elapsed_ns, errors);
    }
 complete(&done); while (!kthread_should_stop()) schedule_timeout_interruptible(HZ); return 0;
}
static void release(void) { vfree(original); vfree(prepared); vfree(page); }
static int __init start(void)
{
 struct task_struct *task;
 unsigned int a, b, c, d, supported = boot_cpu_has(X86_FEATURE_XSAVE), enabled = !!(native_read_cr4() & X86_CR4_OSXSAVE);
 cpuid_count(0xd, 0, &a, &b, &c, &d); supported_mask = ((u64)d << 32) | a; enabled_size = b;
 cpuid_count(0xd, 1, &a, &b, &c, &d); compacted_supported = !!(a & 2);
 cpuid_count(0xd, 2, &a, &b, &c, &d); avx_size = a; avx_offset = b;
 if (!supported || !enabled || !compacted_supported || !boot_cpu_has(X86_FEATURE_AVX) || num_online_cpus() != 4 || PAGE_SIZE != 4096 || enabled_size != 832 || avx_offset != 576) return -EOPNOTSUPP;
 asm volatile("xgetbv" : "=a"(a), "=d"(d) : "c"(0)); xcr0 = ((u64)d << 32) | a;
 if (xcr0 != 7) return -EOPNOTSUPP;
 original = vzalloc(PAGE_SIZE); prepared = vzalloc(PAGE_SIZE); page = vmalloc(PAGE_SIZE);
 if (!original || !prepared || !page) { release(); return -ENOMEM; }
 if (!vmalloc_to_page(page) || vmalloc_to_page(page + PAGE_SIZE)) { release(); return -EINVAL; }
 pr_info("PX3_RESTORE_COMPACT_SETUP online_cpus=%u layouts=3 variants=7 slots=3 trials=%u supported=%u enabled=%u compacted_supported=%u supported_mask=%llu xcr0=%llu enabled_size=%u avx_offset=%u avx_size=%u original_base=%llu prepared_base=%llu page_base=%llu guard_unmapped=1 setup_errors=0\n",
         num_online_cpus(), TRIALS, supported, enabled, compacted_supported, supported_mask, xcr0, enabled_size, avx_offset, avx_size, (u64)original, (u64)prepared, (u64)page);
 task = kthread_create(worker, NULL, "px3-restore-compact");
 if (IS_ERR(task)) { release(); return PTR_ERR(task); }
 kthread_bind(task, 1); wake_up_process(task); wait_for_completion(&done); kthread_stop(task); release();
 pr_info("PX3_RESTORE_COMPACT_RESULT cases=%u pf_cases=%u gp_cases=%u successes=%u failures=%u\n", cases, pf_cases, gp_cases, successes, failures);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start); module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: XRSTOR64 standard versus compacted header semantics");
