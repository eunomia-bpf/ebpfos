// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* The functions below are the shared JIT's exported bodies, linked as ELF. */
#include <linux/jump_label.h>
#include <linux/module.h>
#include <asm/irqflags.h>

extern struct static_key_false asmjit_test_key;
extern unsigned long asmjit_test_fault_address;
extern unsigned long asmjit_native_expected(u32 pattern, unsigned long input);
extern u32 asmjit_pattern0(unsigned long input);
extern u32 asmjit_pattern1(unsigned long input);
extern u32 asmjit_pattern2(unsigned long input);
extern u32 asmjit_pattern3(unsigned long input);
extern u32 asmjit_pattern4(unsigned long input);
extern u32 asmjit_pattern5(unsigned long input);

static unsigned int checks;
module_param(checks, uint, 0444);

static int __init asmjit_aot_init(void)
{
	u32 (*functions[])(unsigned long) = {
		asmjit_pattern0, asmjit_pattern1, asmjit_pattern2, asmjit_pattern3, asmjit_pattern4, asmjit_pattern5,
	};
	unsigned int pattern, enabled, bit = 0;
	register unsigned long scratch asm("r12") = 0x123456789abcdef0UL;

	for (pattern = 0; pattern < ARRAY_SIZE(functions); pattern++)
		for (enabled = 0; enabled < (pattern == 0 || pattern == 5 ? 3 : 1); enabled++) {
			unsigned long input = pattern == 2 ? 19 : pattern == 4 ? asmjit_test_fault_address : 0, before, after;
			u32 expected, actual;
			bool match;

			if (enabled == 1)
				static_branch_enable(&asmjit_test_key);
			else
				static_branch_disable(&asmjit_test_key);
			expected = asmjit_native_expected(pattern, input);
			before = native_save_fl();
			asm volatile("" : "+r"(scratch));
			actual = functions[pattern](input);
			asm volatile("" : "+r"(scratch));
			after = native_save_fl();
			match = expected == actual && (pattern != 4 || expected == (u32)-14) &&
				!((before ^ after) & X86_EFLAGS_IF) &&
				scratch == 0x123456789abcdef0UL;
			pr_info("ASMJIT AOT pattern=%u enabled=%u native=%u actual=%u irq=%lu scratch=%lx match=%u\n",
				pattern, enabled == 1, expected, actual,
				(before ^ after) & X86_EFLAGS_IF, scratch, match);
			if (match)
				checks |= BIT(bit);
			bit++;
		}
	return checks == 1023 ? 0 : -EINVAL;
}

static void __exit asmjit_aot_exit(void) {}
module_init(asmjit_aot_init);
module_exit(asmjit_aot_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native patcher control for exported BPF inline assembly");
