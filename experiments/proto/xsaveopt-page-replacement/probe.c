// SPDX-License-Identifier: GPL-2.0
/* Native save control. Canary-filled diagnostic images are never restored. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/ktime.h>
#include <linux/mm.h>
#include <linux/vmalloc.h>
#include <asm/pgtable.h>
#include <asm/cpufeature.h>
#include <asm/fpu/api.h>
#include <asm/msr.h>

#define TRIALS 8
#define SPAN 832
static DECLARE_COMPLETION(done);
static unsigned char *original, *initial, *standard, *optimized, *baseline, *target, *twin, *replacement;
static pte_t *ptep;
static u64 original_value, replacement_value, selected_value, control;
static const u64 masks[] = {2, 4, 7};
static u64 pattern[4], mask, fillword;
static unsigned int mode, filler, slot, trial, prepared_mxcsr;
static unsigned int cases, failures;
struct observation {
 u64 original[4], before[4], after[4], restored[4], caller[4], mapping[2];
 u64 standard_armed, standard_returned, optimized_armed, optimized_returned;
 u64 standard_ax, standard_dx, standard_address, optimized_ax, optimized_dx, optimized_address;
 unsigned int original_mxcsr, before_mxcsr, after_mxcsr, restored_mxcsr, caller_mxcsr;
};
static struct observation obs;
static unsigned char bits[104];
static void emit_image(unsigned char *image, unsigned int opcode)
{
 unsigned int i, changed = 0, legacy = 0, header = 0, avx = 0, outside = 0, reserved = 0;
 u64 bv, comp, low0, low1, high0, high1;
 unsigned int mxcsr;
 memset(bits, 0, sizeof(bits));
 for (i = 0; i < PAGE_SIZE; ++i) if (image[i] != (opcode ? baseline[i] : filler)) {
  ++changed;
  if (i < SPAN) bits[i / 8] |= 1U << (i % 8);
  if (i < 512) ++legacy; else if (i < 576) ++header; else if (i < SPAN) ++avx; else ++outside;
  if (i >= 528 && i < 576) ++reserved;
 }
 memcpy(&bv, image + 512, 8); memcpy(&comp, image + 520, 8); memcpy(&mxcsr, image + 24, 4);
 memcpy(&low0, image + 160, 8); memcpy(&low1, image + 168, 8);
 memcpy(&high0, image + 576, 8); memcpy(&high1, image + 584, 8);
 pr_info("PX3_SAVE_REMAP_IMAGE mode=%u filler=%u slot=%u trial=%u opcode=%u changed=%u legacy=%u header=%u avx=%u outside=%u reserved=%u bv=%llu comp=%llu mxcsr=%u low0=%llu low1=%llu high0=%llu high1=%llu\n",
         mode, filler, slot, trial, opcode, changed, legacy, header, avx, outside, reserved, bv, comp, mxcsr, low0, low1, high0, high1);
 for (i = 0; i < 2; ++i)
  pr_info("PX3_SAVE_REMAP_BITS mode=%u filler=%u slot=%u trial=%u opcode=%u chunk=%u bits=%*phN\n",
          mode, filler, slot, trial, opcode, i, i ? 40 : 64, bits + i * 64);
 for (i = 0; i < SPAN / 64; ++i)
  pr_info("PX3_SAVE_REMAP_BYTES mode=%u filler=%u slot=%u trial=%u opcode=%u chunk=%u bytes=%*phN\n",
          mode, filler, slot, trial, opcode, i, 64, image + i * 64);
 failures += !!(outside || reserved);
}
static int worker(void *unused)
{
 for (mode = 0; mode < 8; ++mode)
  for (slot = 0; slot < ARRAY_SIZE(masks); ++slot)
   for (filler = 0x5a; filler <= 0xa5; filler += 0x4b)
    for (trial = 0; trial < TRIALS; ++trial) {
     unsigned int i, errors = 0, context_errors, flag_errors, other_errors;
     unsigned int entry_pc = preempt_count(), entry_irq = irqs_disabled(), entry_pf = pagefault_disabled();
     unsigned int cpu, pc, hard, usable, window_irq;
     unsigned long irq_flags;
     u64 begin, elapsed;
     memset(&obs, 0, sizeof(obs)); memset(original, 0, PAGE_SIZE);
     memset(standard, filler, PAGE_SIZE); memset(optimized, filler, PAGE_SIZE);
     mask = masks[slot]; prepared_mxcsr = 0x3f80;
     fillword = 0x0101010101010101ULL * filler; *(u64 *)baseline = fillword; target = twin;
     selected_value = mode & 2 ? replacement_value : original_value; control = ((u64)mode << 32) | mask;
     memset(initial, 0, PAGE_SIZE); *(u32 *)(initial + 24) = 0x1f80; *(u64 *)(initial + PAGE_SIZE - 8) = 0x1111111111111111ULL;
     for (i = 0; i < 4; ++i) {
      pattern[i] = (0x1122334455667788ULL + i * 0x1111111111111111ULL) ^ ((u64)trial << 48);
     }
     preempt_disable(); kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR);
     cpu = raw_smp_processor_id(); pc = preempt_count(); hard = in_hardirq(); usable = irq_fpu_usable();
     local_irq_save(irq_flags); window_irq = irqs_disabled(); begin = ktime_get_ns();
     /* No ordinary C runs between preparing the state and restoring it. Only
      * known-valid images are restored; the saved-state virtual address stays fixed while its page may change.
      * Original PTE and translation are restored before returning to C. */
     asm volatile(
      "vmovdqu %%ymm0, %[original_words]\n\tstmxcsr %[original_mxcsr]\n\t"
      "movq %[original_ptr], %%rsi\n\tmovl $7, %%eax\n\txorl %%edx, %%edx\n\txsave64 (%%rsi)\n\t"
      "movq %[initial_ptr], %%rsi\n\tmovl $7, %%eax\n\txorl %%edx, %%edx\n\txrstor64 (%%rsi)\n\t"
      "movl $0x3f80, 24(%%rsi)\n\tldmxcsr 24(%%rsi)\n\tvmovdqu %[pattern], %%ymm0\n\t"
      "movq %[initial_ptr], %%rsi\n\tmovl $7, %%eax\n\txorl %%edx, %%edx\n\t"
      "movq %[control], %%rcx\n\tshrq $32, %%rcx\n\ttestl $1, %%ecx\n\tjnz 1f\n\txsave64 (%%rsi)\n\tjmp 2f\n\t1: xsavec64 (%%rsi)\n\t2: "
      "movq %[initial_ptr], %%rsi\n\tmovq %[replacement_ptr], %%rdi\n\tmovl $512, %%ecx\n\trep movsq\n\t"
      "movq %[replacement_ptr], %%rsi\n\tmovabsq $0x2222222222222222, %%rax\n\tmovq %%rax, 4088(%%rsi)\n\t"
      "movq %[optimized_ptr], %%rsi\n\tmovl $7, %%eax\n\txorl %%edx, %%edx\n\txrstor64 (%%rsi)\n\t"
      "movq %[baseline_ptr], %%rdi\n\tmovq (%%rdi), %%rax\n\t"
      "movq %[initial_ptr], %%rsi\n\tmovq %%rax, 160(%%rsi)\n\tmovq %%rax, 168(%%rsi)\n\t"
      "movq %%rax, 576(%%rsi)\n\tmovq %%rax, 584(%%rsi)\n\t"
      "movq %[replacement_ptr], %%rsi\n\tmovq %%rax, 160(%%rsi)\n\tmovq %%rax, 168(%%rsi)\n\t"
      "movq %%rax, 576(%%rsi)\n\tmovq %%rax, 584(%%rsi)\n\t"
      "movq %[ptep_ptr], %%rsi\n\tmovq %[selected_pte], %%rax\n\tmovq %%rax, (%%rsi)\n\tmfence\n\t"
      "movq %[optimized_ptr], %%rdi\n\tinvlpg (%%rdi)\n\tmovq (%%rsi), %%rax\n\t"
      "leaq %[mapping], %%rdi\n\tmovq %%rax, (%%rdi)\n\t"
      "movq %[optimized_ptr], %%rsi\n\tmovq 4088(%%rsi), %%rdx\n\tmovq %%rdx, 8(%%rdi)\n\t"
      "movq %[control], %%rcx\n\tshrq $32, %%rcx\n\ttestl $4, %%ecx\n\tjz 3f\n\tvmovdqu %[pattern], %%ymm0\n\t3: "
      "movq %[optimized_ptr], %%rsi\n\tmovq %[baseline_ptr], %%rdi\n\tmovl $512, %%ecx\n\trep movsq\n\t"
      "vmovdqu %%ymm0, %[before]\n\tstmxcsr %[before_mxcsr]\n\t"
      "movq %[standard_ptr], %%rsi\n\tmovq %[control], %%rax\n\tmovl %%eax, %%eax\n\txorl %%edx, %%edx\n\t"
      "pushfq\n\tpopq %[standard_armed]\n\txsave64 (%%rsi)\n\tpushfq\n\tpopq %[standard_returned]\n\t"
      "movq %%rax, %[standard_ax]\n\tmovq %%rdx, %[standard_dx]\n\tmovq %%rsi, %[standard_address]\n\t"
      "movq %[optimized_ptr], %%rsi\n\tmovq %[control], %%rax\n\tmovl %%eax, %%eax\n\txorl %%edx, %%edx\n\t"
      "pushfq\n\tpopq %[optimized_armed]\n\txsaveopt64 (%%rsi)\n\tpushfq\n\tpopq %[optimized_returned]\n\t"
      "movq %%rax, %[optimized_ax]\n\tmovq %%rdx, %[optimized_dx]\n\tmovq %%rsi, %[optimized_address]\n\t"
      "vmovdqu %%ymm0, %[after]\n\tstmxcsr %[after_mxcsr]\n\t"
      "movq %[original_ptr], %%rsi\n\tmovl $7, %%eax\n\txorl %%edx, %%edx\n\txrstor64 (%%rsi)\n\t"
      "movq %[ptep_ptr], %%rsi\n\tmovq %[original_pte], %%rax\n\tmovq %%rax, (%%rsi)\n\tmfence\n\t"
      "movq %[optimized_ptr], %%rdi\n\tinvlpg (%%rdi)\n\t"
      "vmovdqu %%ymm0, %[restored]\n\tstmxcsr %[restored_mxcsr]\n\t"
      : [mapping] "=m"(obs.mapping),
        [original_words] "=m"(obs.original), [original_mxcsr] "=m"(obs.original_mxcsr),
        [before] "=m"(obs.before), [before_mxcsr] "=m"(obs.before_mxcsr),
        [after] "=m"(obs.after), [after_mxcsr] "=m"(obs.after_mxcsr),
        [restored] "=m"(obs.restored), [restored_mxcsr] "=m"(obs.restored_mxcsr),
        [standard_armed] "=m"(obs.standard_armed), [standard_returned] "=m"(obs.standard_returned),
        [optimized_armed] "=m"(obs.optimized_armed), [optimized_returned] "=m"(obs.optimized_returned),
        [standard_ax] "=m"(obs.standard_ax), [standard_dx] "=m"(obs.standard_dx), [standard_address] "=m"(obs.standard_address),
        [optimized_ax] "=m"(obs.optimized_ax), [optimized_dx] "=m"(obs.optimized_dx), [optimized_address] "=m"(obs.optimized_address)
      : [original_ptr] "m"(original), [initial_ptr] "m"(initial), [standard_ptr] "m"(standard), [optimized_ptr] "m"(target), [baseline_ptr] "m"(baseline),
        [control] "m"(control), [pattern] "m"(pattern), [replacement_ptr] "m"(replacement),
        [ptep_ptr] "m"(ptep), [selected_pte] "m"(selected_value), [original_pte] "m"(original_value)
      : "rax", "rdx", "rsi", "rdi", "rcx", "memory", "cc");
     elapsed = ktime_get_ns() - begin;
     local_irq_restore(irq_flags);
     asm volatile("vmovdqu %%ymm0, %0\n\tstmxcsr %1" : "=m"(obs.caller), "=m"(obs.caller_mxcsr) :: "memory");
     context_errors = cpu != 1 || hard || usable || !window_irq || raw_smp_processor_id() != cpu || preempt_count() != pc || irqs_disabled() != entry_irq;
     kernel_fpu_end(); preempt_enable();
     context_errors += preempt_count() != entry_pc || irqs_disabled() != entry_irq || pagefault_disabled() != entry_pf;
     for (i = 0; i < 4; ++i) {
      u64 expected = pattern[i];
      errors += obs.before[i] != expected || obs.after[i] != expected || obs.restored[i] != obs.original[i] || obs.caller[i] != obs.original[i];
     }
     errors += obs.before_mxcsr != prepared_mxcsr || obs.after_mxcsr != prepared_mxcsr || obs.restored_mxcsr != obs.original_mxcsr || obs.caller_mxcsr != obs.original_mxcsr;
     other_errors = !!memcmp(mode & 2 ? initial : replacement, baseline, SPAN);
     errors += other_errors || pte_val(READ_ONCE(*ptep)) != original_value;
     errors += pte_pfn(__pte(obs.mapping[0])) != pte_pfn(__pte(selected_value));
     errors += obs.mapping[1] != (mode & 2 ? 0x2222222222222222ULL : 0x1111111111111111ULL);
     errors += obs.standard_ax != mask || obs.optimized_ax != mask || obs.standard_dx || obs.optimized_dx || obs.standard_address != (u64)standard || obs.optimized_address != (u64)target;
     flag_errors = obs.standard_armed != obs.standard_returned || obs.optimized_armed != obs.optimized_returned || (obs.standard_armed & 512) || (obs.optimized_armed & 512);
     pr_info("PX3_SAVE_REMAP_CASE mode=%u filler=%u slot=%u trial=%u mask=%llu restore_address=%llu cpu=%u pc=%u hard=%u usable=%u window_irq=%u entry_pc=%u entry_irq=%u entry_pf=%u original_mxcsr=%u before_mxcsr=%u after_mxcsr=%u restored_mxcsr=%u caller_mxcsr=%u elapsed_ns=%llu errors=%u context_errors=%u flag_errors=%u other_errors=%u\n",
             mode, filler, slot, trial, mask, (u64)twin, cpu, pc, hard, usable, window_irq, entry_pc, entry_irq, entry_pf, obs.original_mxcsr, obs.before_mxcsr, obs.after_mxcsr, obs.restored_mxcsr, obs.caller_mxcsr, elapsed, errors, context_errors, flag_errors, other_errors);
     pr_info("PX3_SAVE_REMAP_MAP mode=%u filler=%u slot=%u trial=%u selected_pte=%llu active_pte=%llu original_pte=%llu restored_pte=%llu marker=%llu\n",
             mode, filler, slot, trial, selected_value, obs.mapping[0], original_value, (u64)pte_val(READ_ONCE(*ptep)), obs.mapping[1]);
     for (i = 0; i < 4; ++i)
      pr_info("PX3_SAVE_REMAP_WORD mode=%u filler=%u slot=%u trial=%u word=%u original=%llu before=%llu after=%llu restored=%llu caller=%llu pattern=%llu\n", mode, filler, slot, trial, i, obs.original[i], obs.before[i], obs.after[i], obs.restored[i], obs.caller[i], pattern[i]);
     pr_info("PX3_SAVE_REMAP_REG mode=%u filler=%u slot=%u trial=%u standard_ax=%llu standard_dx=%llu standard_address=%llu optimized_ax=%llu optimized_dx=%llu optimized_address=%llu standard_armed=%llu standard_returned=%llu optimized_armed=%llu optimized_returned=%llu\n",
             mode, filler, slot, trial, obs.standard_ax, obs.standard_dx, obs.standard_address, obs.optimized_ax, obs.optimized_dx, obs.optimized_address, obs.standard_armed, obs.standard_returned, obs.optimized_armed, obs.optimized_returned);
     emit_image(standard, 0); emit_image(mode & 2 ? replacement : initial, 1);
     for (i = 0; i < SPAN / 64; ++i)
      pr_info("PX3_SAVE_REMAP_BYTES mode=%u filler=%u slot=%u trial=%u opcode=2 chunk=%u bytes=%*phN\n", mode, filler, slot, trial, i, 64, baseline + i * 64);
     ++cases; failures += !!(errors || context_errors || flag_errors);
    }
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 struct task_struct *task;
 struct page *alias_page;
 unsigned int level;
 unsigned int a, b, c, d, supported = boot_cpu_has(X86_FEATURE_XSAVE), enabled = !!(native_read_cr4() & X86_CR4_OSXSAVE);
 unsigned int size, avx_offset, avx_size, optimized_supported, compacted_supported;
 u64 xcr0, supported_mask;
 cpuid_count(0xd, 0, &a, &b, &c, &d); size = b; supported_mask = ((u64)d << 32) | a;
 cpuid_count(0xd, 1, &a, &b, &c, &d); optimized_supported = !!(a & 1); compacted_supported = !!(a & 2);
 cpuid_count(0xd, 2, &a, &b, &c, &d); avx_offset = b; avx_size = a;
 if (!supported || !enabled || !optimized_supported || !compacted_supported || num_online_cpus() != 4) return -EOPNOTSUPP;
 asm volatile("xgetbv" : "=a"(a), "=d"(d) : "c"(0)); xcr0 = ((u64)d << 32) | a;
 if (xcr0 != 7 || size != SPAN || avx_offset != 576 || avx_size != 256) return -EOPNOTSUPP;
 original = (void *)get_zeroed_page(GFP_KERNEL); initial = (void *)get_zeroed_page(GFP_KERNEL);
 standard = (void *)get_zeroed_page(GFP_KERNEL); optimized = initial; baseline = (void *)get_zeroed_page(GFP_KERNEL); replacement = (void *)get_zeroed_page(GFP_KERNEL);
 if (!original || !initial || !standard || !optimized || !baseline || !replacement) { task = ERR_PTR(-ENOMEM); goto release; }
 alias_page = virt_to_page(initial);
 twin = vmap(&alias_page, 1, VM_MAP, PAGE_KERNEL);
 if (!twin) { task = ERR_PTR(-ENOMEM); goto release; }
 ptep = lookup_address((unsigned long)twin, &level);
 if (!ptep || level != PG_LEVEL_4K || !pte_present(*ptep) || !pte_write(*ptep) || vmalloc_to_page(twin) != alias_page) {
  task = ERR_PTR(-EFAULT); goto release;
 }
 original_value = pte_val(READ_ONCE(*ptep));
 replacement_value = pte_val(pfn_pte(page_to_pfn(virt_to_page(replacement)), PAGE_KERNEL));
 pr_info("PX3_SAVE_REMAP_LAYOUT pfn_a=%lu pfn_b=%lu ptep=%llu original_pte=%llu replacement_pte=%llu replacement_base=%llu level=%u\n",
         page_to_pfn(alias_page), page_to_pfn(virt_to_page(replacement)), (u64)ptep, original_value, replacement_value, (u64)replacement, level);
 *(u32 *)(initial + 24) = 0x1f80;
 pr_info("PX3_SAVE_REMAP_SETUP online_cpus=%u modes=8 fillers=2 slots=3 trials=%u supported=%u enabled=%u optimized_supported=%u compacted_supported=%u supported_mask=%llu xcr0=%llu enabled_size=%u avx_offset=%u avx_size=%u original_base=%llu initial_base=%llu standard_base=%llu optimized_base=%llu baseline_base=%llu twin_base=%llu\n",
         num_online_cpus(), TRIALS, supported, enabled, optimized_supported, compacted_supported, supported_mask, xcr0, size, avx_offset, avx_size, (u64)original, (u64)initial, (u64)standard, (u64)optimized, (u64)baseline, (u64)twin);
 task = kthread_create(worker, NULL, "px3-opt-remap");
 if (IS_ERR(task)) goto release;
 kthread_bind(task, 1); wake_up_process(task); wait_for_completion(&done); kthread_stop(task);
release:
 if (twin) vunmap(twin);
 if (original) free_page((unsigned long)original);
 if (initial) free_page((unsigned long)initial);
 if (standard) free_page((unsigned long)standard);
 if (replacement) free_page((unsigned long)replacement);
 if (baseline) free_page((unsigned long)baseline);
 if (IS_ERR(task)) return PTR_ERR(task);
 pr_info("PX3_SAVE_REMAP_RESULT cases=%u save_instructions=%u failures=%u\n", cases, 2 * cases, failures);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: XSAVEOPT after replacing the page behind a fixed virtual address");
