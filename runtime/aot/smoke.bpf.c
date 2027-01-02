// SPDX-License-Identifier: GPL-2.0-only OR MIT
#define SEC(name) __attribute__((section(name), used))
__attribute__((noinline)) unsigned long aot_smoke(unsigned long x)
{
	return (x * 17 + 29) ^ (x >> 3);
}
__attribute__((noinline)) unsigned long aot_branch(unsigned long x)
{
	volatile unsigned long result;

	switch (x & 3) {
	case 0: result = x + 7; break;
	case 1: result = x + 11; break;
	default: result = x + 3;
	}
	return result;
}
__attribute__((noinline)) unsigned long aot_frame(unsigned long x)
{
	volatile unsigned long slots[128];

	asm volatile("" : : "r"(slots) : "memory");
	slots[0] = x;
	slots[127] = x ^ 0xa35912f0e4b76c8dUL;
	return slots[0] + slots[127];
}
SEC("socket") int smoke(void *context)
{
	return aot_smoke(123) + aot_branch(123) + aot_frame(123);
}
char _license[] SEC("license") = "GPL";

SEC("socket") int numeric(void *context)
{
	volatile unsigned long value = 0x7abc0123456789deUL;

	asm volatile("" : : "r"(&value) : "memory");
	return value;
}

SEC("socket") int data_reference(void *context)
{
	volatile unsigned long value = 0x7abc0123456789deUL;

	asm volatile("" : : "r"(&value) : "memory");
	return value;
}
