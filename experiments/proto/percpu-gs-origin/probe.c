// SPDX-License-Identifier: GPL-2.0-only
// Native Linux carrier: original CPU areas, no state change to GS or CR4.
#include <linux/module.h>
#include <linux/percpu.h>
#include <linux/cpu.h>
#include <linux/sched.h>
#include <linux/slab.h>
#include <asm/msr.h>
#include <asm/msr-index.h>
#include <asm/cpufeature.h>
#include <asm/special_insns.h>
static DEFINE_PER_CPU(u64, proto_value);
static int __init start(void)
{
 struct cpumask *saved;
 unsigned int round, cpu, failures = 0, cases = 0, reads = 0;
 int affinity_restore;
 if (num_online_cpus() != 4) return -EINVAL;
 saved = kmalloc(cpumask_size(), GFP_KERNEL);
 if (!saved) return -ENOMEM;
 cpumask_copy(saved, current->cpus_ptr);
 for (round = 0; round < 16; ++round) {
  for_each_online_cpu(cpu) {
   unsigned long gs, delta, template, selected, plain_lea, gs_lea, gs_value;
   unsigned long direct_base = 0, cr4;
   unsigned int observed, pc, post_pc, bad = 0, available;
   u64 wanted = 1000 + round * 4 + cpu;
   int rc = set_cpus_allowed_ptr(current, cpumask_of(cpu));
   if (rc) { ++failures; goto restore; }
   preempt_disable();
   observed = smp_processor_id(); pc = preempt_count();
   per_cpu(proto_value, cpu) = wanted;
   template = (unsigned long)&proto_value;
   selected = (unsigned long)this_cpu_ptr(&proto_value);
   delta = this_cpu_read(this_cpu_off);
   rdmsrl(MSR_GS_BASE, gs);
   cr4 = __read_cr4();
   available = boot_cpu_has(X86_FEATURE_FSGSBASE) && (cr4 & X86_CR4_FSGSBASE);
   if (available) { asm volatile("rdgsbase %0" : "=r"(direct_base)); ++reads; }
   asm volatile("leaq (%1), %0" : "=r"(plain_lea) : "r"(template));
   // Keep the actual GS prefix on LEA, whose effective address ignores it.
   asm volatile(".byte 0x65; leaq (%1), %0" : "=r"(gs_lea) : "r"(template));
   asm volatile("movq %%gs:(%1), %0" : "=r"(gs_value) : "r"(template) : "memory");
   bad += observed != cpu;
   bad += delta != __per_cpu_offset[cpu] || gs != delta;
   bad += selected != template + gs;
   bad += plain_lea != template || gs_lea != template || gs_lea == selected;
   bad += gs_value != wanted || *(u64 *)selected != wanted;
   bad += available && direct_base != gs;
   post_pc = preempt_count(); bad += post_pc != pc;
   preempt_enable();
   ++cases; failures += bad;
   pr_info("PX_GS_CASE round=%u cpu=%u observed=%u gs=%lx delta=%lx template=%lx selected=%lx plain_lea=%lx gs_lea=%lx gs_value=%lu wanted=%llu available=%u rdgsbase=%lx cr4=%lx pc=%u post_pc=%u bad=%u\n",
    round, cpu, observed, gs, delta, template, selected, plain_lea, gs_lea, gs_value, wanted, available, direct_base, cr4, pc, post_pc, bad);
  }
 }
restore:
 affinity_restore = set_cpus_allowed_ptr(current, saved);
 failures += affinity_restore != 0;
 kfree(saved);
 pr_info("PX_GS_RESULT cases=%u cpus=%u rdgsbase_reads=%u failures=%u affinity_restore=%d\n", cases, num_online_cpus(), reads, failures, affinity_restore);
 return failures ? -EINVAL : 0;
}
static void __exit stop(void) {}
module_init(start); module_exit(stop);
MODULE_LICENSE("GPL"); MODULE_DESCRIPTION("Native GS origin and per-CPU address prototype");
