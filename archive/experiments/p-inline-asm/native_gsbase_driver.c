// SPDX-License-Identifier: GPL-2.0-only
/* One GS-base family: original CPU/IRQ envelopes and a complete restore. */
#include <asm/fsgsbase.h>
#include <asm/irqflags.h>
#include <asm/processor.h>
#ifdef NATIVE_KERNEL_BUILTIN
#include <linux/init.h>
#include <linux/printk.h>
#define SEC(name)
#else
#define SEC(name) __attribute__((section(name), used))
#endif
struct request { unsigned int function, seed; };
struct answer { int result; unsigned int untouched; unsigned long values[4]; };
volatile struct answer closure_answer SEC(".bss.answer");

SEC("syscall") int write_closure_driver(const struct request *request)
{
	unsigned long seed = request->seed & 511;
	unsigned long entry = native_save_fl(), outer = entry;
	unsigned long first = (seed << 32) | (seed << 12) | 0x80;
	unsigned long second = (1UL << 46) | (seed << 20) | 0x180;
	unsigned long saved, got_first, got_second, restored, before, after;
	if (request->function)
		native_irq_disable();
	before = native_save_fl();
	native_irq_disable();
	saved = x86_gsbase_read_cpu_inactive();
	/* The contract admits low canonical addresses; decline before changing
	 * anything when the original value cannot be restored through it. */
	if (saved > 0x7fffffffffffUL) {
		if (entry & 512)
			native_irq_enable();
		closure_answer.result = -1;
		closure_answer.untouched = 1;
		return 0;
	}
	x86_gsbase_write_cpu_inactive(first);
	got_first = x86_gsbase_read_cpu_inactive();
	x86_gsbase_write_cpu_inactive(second);
	got_second = x86_gsbase_read_cpu_inactive();
	x86_gsbase_write_cpu_inactive(saved);
	restored = x86_gsbase_read_cpu_inactive();
	current_save_fsgs();
	if (before & 512)
		native_irq_enable();
	after = native_save_fl();
	if (request->function && (outer & 512))
		native_irq_enable();
	closure_answer.result = 0;
	closure_answer.untouched = got_first != first || got_second != second ||
		restored != saved || ((before ^ after) & 512) ||
		((entry ^ native_save_fl()) & 512);
	closure_answer.values[0] = got_first;
	closure_answer.values[1] = got_second;
	closure_answer.values[2] = saved;
	closure_answer.values[3] = restored;
	return 0;
}
#ifndef NATIVE_KERNEL_BUILTIN
char closure_license[] SEC("license") = "GPL";
#else
static bool enabled;
static int __init enable_oracle(char *unused) { enabled = true; return 1; }
__setup("p_gsbase_native", enable_oracle);
static int __init gsbase_oracle(void)
{
	pr_err("GSBASE_CONTEXT fsgsbase=%d fred=%d xenpv=%d\n",
		boot_cpu_has(X86_FEATURE_FSGSBASE), cpu_feature_enabled(X86_FEATURE_FRED),
		cpu_feature_enabled(X86_FEATURE_XENPV));
	if (!enabled)
		return 0;
	for (unsigned int function = 0; function < 2; ++function)
		for (unsigned int seed = 0; seed < 512; ++seed) {
			struct request request = { function, seed };
			write_closure_driver(&request);
			pr_err("CASE %u %u %d %u %lu %lu %lu %lu\n", function, seed,
				closure_answer.result, closure_answer.untouched,
				closure_answer.values[0], closure_answer.values[1],
				closure_answer.values[2], closure_answer.values[3]);
		}
	pr_err("GSBASE_NATIVE_DONE\n");
	return 0;
}
late_initcall(gsbase_oracle);
#endif
