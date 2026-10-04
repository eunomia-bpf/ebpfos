// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long u64;

u64 f_probe_entry(void)
{
	u64 value;

	__asm__ __volatile__("mov %%cr3,%0" : "=r"(value) : : "memory");
	return value == 0;
}
