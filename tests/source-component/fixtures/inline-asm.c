// SPDX-License-Identifier: GPL-2.0
unsigned long source_fixture(unsigned long value)
{
	asm volatile("cli" ::: "memory");
	return value;
}
