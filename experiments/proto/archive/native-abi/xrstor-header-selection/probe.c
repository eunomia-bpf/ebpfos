// SPDX-License-Identifier: GPL-2.0
/* Native XRSTOR64 header selection; always restore the valid original in asm. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/ktime.h>
#include <linux/vmalloc.h>
#include <linux/uaccess.h>
#include <asm/cpufeature.h>
#include <asm/fpu/api.h>
#include <asm/msr.h>
#include <asm/asm.h>
#include <asm/extable.h>

#define TRIALS 8
static DECLARE_COMPLETION(done);
static unsigned int dirty, variant, slot, cases, failures, gp_cases, successes;
static const u64 masks[7] = {0, 1, 2, 4, 3, 7, 0x8000000000000007ULL};
static unsigned char *original, *test;
static u64 xcr0, supported_mask, pattern[2], replacement[2], caller_after[2];
static unsigned int enabled_size;
struct observation {
 u64 cr4_before, cr4_after, xcr0_before, xcr0_after;
 u64 ax_input, dx_input, ax_after, dx_after, address, address_after, armed, returned, elapsed_ns;
 u64 xmm_before[2], xmm_after[2], xmm_restored[2];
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
 if (dirty) { ax |= 0xdecafbad00000000ULL; dx |= 0x8765432100000000ULL; }
 obs.ax_input = ax; obs.dx_input = dx; obs.address = (u64)test;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled(); obs.usable = irq_fpu_usable();
 local_irq_save(irq_flags); obs.window_irq = irqs_disabled();
 obs.cr4_before = native_read_cr4();
 asm volatile("xgetbv" : "=a"(low), "=d"(high) : "c"(0));
 obs.xcr0_before = ((u64)high << 32) | low;
 begin = ktime_get_ns();
 /* C cannot observe the attempted FPU state. The original image is a full
  * XSAVE64 into zeroed, aligned, mapped memory in this same ownership scope. */
 asm volatile("movdqu %%xmm0, %[xmm_before]\n\tstmxcsr %[mxcsr_before]\n\t"
              "movq %[ax_input], %%rax\n\tmovq %[dx_input], %%rdx\n\tmovq %[address], %%rsi\n\t"
              "pushfq\n\tpopq %[armed]\n\t1: xrstor64 (%%rsi)\n\tjmp 3f\n\t"
              "2: movl $1, %[fault]\n\t3: pushfq\n\tpopq %[returned]\n\t"
              "movq %%rax, %[ax_after]\n\tmovq %%rdx, %[dx_after]\n\tmovq %%rsi, %[address_after]\n\t"
              "movdqu %%xmm0, %[xmm_after]\n\tstmxcsr %[mxcsr_after]\n\t"
              "movl $7, %%eax\n\txorl %%edx, %%edx\n\txrstor64 (%[original])\n\t"
              "movdqu %%xmm0, %[xmm_restored]\n\tstmxcsr %[mxcsr_restored]\n\t"
              _ASM_EXTABLE_TYPE(1b, 2b, EX_TYPE_FAULT)
              : [fault] "+&r"(fault), [ax_after] "=m"(obs.ax_after), [dx_after] "=m"(obs.dx_after),
                [address_after] "=m"(obs.address_after), [armed] "=m"(obs.armed), [returned] "=m"(obs.returned),
                [xmm_before] "=m"(obs.xmm_before), [xmm_after] "=m"(obs.xmm_after), [xmm_restored] "=m"(obs.xmm_restored),
                [mxcsr_before] "=m"(obs.mxcsr_before), [mxcsr_after] "=m"(obs.mxcsr_after), [mxcsr_restored] "=m"(obs.mxcsr_restored)
              : [ax_input] "r"(ax), [dx_input] "r"(dx), [address] "r"(test), [original] "r"(original)
              : "rax", "rdx", "rsi", "memory", "cc");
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
 for (dirty = 0; dirty < 2; ++dirty)
  for (variant = 0; variant < 8; ++variant)
   for (slot = 0; slot < 7; ++slot)
    for (trial = 0; trial < TRIALS; ++trial) {
     unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
     unsigned int cpu, pc, errors, value_errors, flag_errors, i, mxcsr, caller_mxcsr, memory_changed = 0;
     unsigned int fault_expected = (variant >= 2 && variant <= 5) || (variant >= 6 && (masks[slot] & 6));
     unsigned int outcome = 3;
     u64 header, original_header, comp = 0, reserved = 0, expected[2];
     memset(&obs, 0, sizeof(obs)); memset(original, 0, PAGE_SIZE);
     pattern[0] = 0x1122334455667788ULL ^ ((u64)trial << 48);
     pattern[1] = 0x99aabbccddeeff00ULL ^ ((u64)trial << 48);
     replacement[0] = 0x2132435465768798ULL ^ ((u64)trial << 48);
     replacement[1] = 0x89bacbdcedfe0f10ULL ^ ((u64)trial << 48);
     preempt_disable(); cpu = raw_smp_processor_id();
     kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR);
     asm volatile("movdqu %0, %%xmm0\n\txsave64 (%1)" :: "m"(pattern), "r"(original), "a"(7), "d"(0) : "memory");
     memcpy(&original_header, original + 512, 8); memcpy(test, original, PAGE_SIZE);
     header = variant == 1 || variant == 7 ? 0 : variant == 2 ? 0x8000000000000007ULL : variant == 5 ? 15 : 7;
     if (variant == 3) comp = 1;
     if (variant == 4) reserved = 1;
     mxcsr = variant >= 6 ? 0x80003f80U : 0x3f80U;
     memcpy(test + 512, &header, 8); memcpy(test + 520, &comp, 8); memcpy(test + 528, &reserved, 8);
     memcpy(test + 24, &mxcsr, 4); memcpy(test + 160, replacement, 16);
     pc = preempt_count(); operate();
     asm volatile("movdqu %%xmm0, %0\n\tstmxcsr %1" : "=m"(caller_after), "=m"(caller_mxcsr) :: "memory");
     errors = cpu != 1 || cpu != raw_smp_processor_id() || pc != preempt_count() || irqs_disabled() != original_irq;
     kernel_fpu_end(); preempt_enable();
     errors += preempt_count() != original_pc || irqs_disabled() != original_irq || pagefault_disabled() != original_pf;
     errors += obs.cpu != cpu || obs.cpu_after != obs.cpu || obs.pc_after != obs.pc ||
               obs.hard_after != obs.hard || obs.irq_after != obs.irq_disabled || obs.pf_after != obs.pf_disabled ||
               !obs.window_irq || obs.usable || obs.usable_after || obs.hard || obs.irq_disabled != original_irq || obs.pc != pc;
     value_errors = obs.cr4_after != obs.cr4_before || obs.xcr0_before != xcr0 || obs.xcr0_after != xcr0 ||
                    obs.address_after != obs.address || obs.dx_after != obs.dx_input ||
                    obs.fault != !!fault_expected || obs.ax_after != (obs.fault ? 13 : obs.ax_input) ||
                    obs.mxcsr_before != 0x1f80 || obs.mxcsr_restored != obs.mxcsr_before || caller_mxcsr != obs.mxcsr_before;
     for (i = 0; i < 2; ++i) {
      value_errors += obs.xmm_before[i] != pattern[i] || obs.xmm_restored[i] != pattern[i] || caller_after[i] != pattern[i];
      expected[i] = !(masks[slot] & 2) ? pattern[i] : header & 2 ? replacement[i] : 0;
      if (!obs.fault) value_errors += obs.xmm_after[i] != expected[i];
     }
     if (!obs.fault) value_errors += obs.mxcsr_after != ((masks[slot] & 6) ? mxcsr : obs.mxcsr_before);
     if (obs.xmm_after[0] == pattern[0] && obs.xmm_after[1] == pattern[1]) outcome = 0;
     else if (obs.xmm_after[0] == replacement[0] && obs.xmm_after[1] == replacement[1]) outcome = 1;
     else if (!obs.xmm_after[0] && !obs.xmm_after[1]) outcome = 2;
     /* Check that the restore operation did not write its source image. */
     for (i = 0; i < PAGE_SIZE; ++i) {
      unsigned char want = original[i];
      if (i >= 512 && i < 520) want = ((unsigned char *)&header)[i - 512];
      else if (i >= 520 && i < 528) want = ((unsigned char *)&comp)[i - 520];
      else if (i >= 528 && i < 536) want = ((unsigned char *)&reserved)[i - 528];
      else if (i >= 24 && i < 28) want = ((unsigned char *)&mxcsr)[i - 24];
      else if (i >= 160 && i < 176) want = ((unsigned char *)replacement)[i - 160];
      memory_changed += test[i] != want;
     }
     value_errors += !!memory_changed; flag_errors = obs.armed != obs.returned || (obs.armed & 512);
     failures += !!(errors || value_errors || flag_errors); gp_cases += obs.fault && obs.ax_after == 13; successes += !obs.fault; ++cases;
     pr_info("PX3_XRSTOR_CASE dirty=%u variant=%u slot=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u window_irq=%u usable=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u usable_after=%u\n",
             dirty, variant, slot, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled, obs.window_irq, obs.usable,
             obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after, obs.usable_after);
     pr_info("PX3_XRSTOR_STATE dirty=%u variant=%u slot=%u trial=%u mask=%llu ax_input=%llu dx_input=%llu ax_after=%llu dx_after=%llu address=%llu address_after=%llu fault=%u\n",
             dirty, variant, slot, trial, masks[slot], obs.ax_input, obs.dx_input, obs.ax_after, obs.dx_after, obs.address, obs.address_after, obs.fault);
     pr_info("PX3_XRSTOR_IMAGE dirty=%u variant=%u slot=%u trial=%u header=%llu original_header=%llu comp=%llu reserved=%llu mxcsr=%u memory_changed=%u mxcsr_before=%u mxcsr_after=%u mxcsr_restored=%u caller_mxcsr=%u outcome=%u\n",
             dirty, variant, slot, trial, header, original_header, comp, reserved, mxcsr, memory_changed, obs.mxcsr_before, obs.mxcsr_after, obs.mxcsr_restored, caller_mxcsr, outcome);
     pr_info("PX3_XRSTOR_WORDS dirty=%u variant=%u slot=%u trial=%u pattern0=%llu pattern1=%llu replacement0=%llu replacement1=%llu xmm_before0=%llu xmm_before1=%llu xmm_after0=%llu xmm_after1=%llu\n",
             dirty, variant, slot, trial, pattern[0], pattern[1], replacement[0], replacement[1], obs.xmm_before[0], obs.xmm_before[1], obs.xmm_after[0], obs.xmm_after[1]);
     pr_info("PX3_XRSTOR_TAIL dirty=%u variant=%u slot=%u trial=%u xmm_restored0=%llu xmm_restored1=%llu caller_after0=%llu caller_after1=%llu xcr0_before=%llu xcr0_after=%llu cr4_before=%llu cr4_after=%llu armed=%llu returned=%llu value_errors=%u flag_errors=%u elapsed_ns=%llu context_errors=%u\n",
             dirty, variant, slot, trial, obs.xmm_restored[0], obs.xmm_restored[1], caller_after[0], caller_after[1], obs.xcr0_before, obs.xcr0_after, obs.cr4_before, obs.cr4_after, obs.armed, obs.returned, value_errors, flag_errors, obs.elapsed_ns, errors);
    }
 complete(&done); while (!kthread_should_stop()) schedule_timeout_interruptible(HZ); return 0;
}
static int __init start(void)
{
 struct task_struct *task;
 unsigned int a, b, c, d, supported = boot_cpu_has(X86_FEATURE_XSAVE), enabled = !!(native_read_cr4() & X86_CR4_OSXSAVE);
 cpuid_count(0xd, 0, &a, &b, &c, &d); supported_mask = ((u64)d << 32) | a; enabled_size = b;
 if (!supported || !enabled || num_online_cpus() != 4 || PAGE_SIZE != 4096 || enabled_size > PAGE_SIZE) return -EOPNOTSUPP;
 asm volatile("xgetbv" : "=a"(a), "=d"(d) : "c"(0)); xcr0 = ((u64)d << 32) | a;
 if (xcr0 != 7 || supported_mask & (1ULL << 63)) return -EOPNOTSUPP;
 original = vzalloc(PAGE_SIZE); test = vzalloc(PAGE_SIZE);
 if (!original || !test) { vfree(original); vfree(test); return -ENOMEM; }
 pr_info("PX3_XRSTOR_SETUP online_cpus=%u dirty_modes=2 variants=8 slots=7 trials=%u supported=%u enabled=%u supported_mask=%llu xcr0=%llu enabled_size=%u original_base=%llu test_base=%llu setup_errors=0\n",
         num_online_cpus(), TRIALS, supported, enabled, supported_mask, xcr0, enabled_size, (u64)original, (u64)test);
 task = kthread_create(worker, NULL, "px3-xrstor");
 if (IS_ERR(task)) { vfree(original); vfree(test); return PTR_ERR(task); }
 kthread_bind(task, 1); wake_up_process(task); wait_for_completion(&done); kthread_stop(task); vfree(original); vfree(test);
 pr_info("PX3_XRSTOR_RESULT cases=%u gp_cases=%u successes=%u failures=%u\n", cases, gp_cases, successes, failures);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start); module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: XRSTOR64 header validity, selection and initialization");
