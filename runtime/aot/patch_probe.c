// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Exercise native module patchers on actual A1 objects. Test module only. */
#include <linux/module.h>
#include <linux/jump_label.h>
#include <linux/static_call.h>
#include <linux/string.h>

extern unsigned long aot_smoke(unsigned long);
extern unsigned long aot_branch(unsigned long);
extern unsigned long aot_frame(unsigned long);
extern unsigned int smoke(void *);
DEFINE_STATIC_KEY_TRUE(aot_probe_key);
DEFINE_STATIC_CALL(aot_probe_call, aot_smoke);
static unsigned int checks;
module_param(checks, uint, 0444);

static unsigned long replacement(unsigned long value)
{
	return aot_smoke(value) + 1000;
}

static int __init probe_init(void)
{
	unsigned int expected = aot_smoke(123) + aot_branch(123) + aot_frame(123);
	unsigned long entry = (unsigned long)aot_smoke;

	/* The native alternatives patcher replaced the entry NOP with LFENCE. */
	asm volatile("" : "+r"(entry));
	if (!memcmp((u8 *)entry + 4, "\x0f\xae\xe8", 3)) checks |= 1;
	if (aot_branch(0) == 7) checks |= 2;
	static_branch_disable(&aot_probe_key);
	if (aot_branch(0) == 18) checks |= 4;
	static_branch_enable(&aot_probe_key);
	if (aot_branch(0) == 7) checks |= 8;
	if (smoke(NULL) == expected) checks |= 16;
	static_call_update(aot_probe_call, replacement);
	if (smoke(NULL) == expected + 1000) checks |= 32;
	static_call_update(aot_probe_call, aot_smoke);
	if (smoke(NULL) == expected) checks |= 64;
	pr_info("aot_patch_probe checks=%u\n", checks);
	return checks == 127 ? 0 : -EINVAL;
}
static void __exit probe_exit(void) {}
module_init(probe_init);
module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native patcher controls for relocatable x86 BPF JIT objects");
