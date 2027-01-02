// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Read-only GS family control; the BPF arm binds Linux's original CPU slot.
int cpu_number __attribute__((section(".data..percpu..hot..cpu_number")));
unsigned long read_cpu_number(unsigned long unused_a, unsigned long unused_b)
{
    int value;
    asm volatile("movl %%gs:%1, %0" : "=r"(value) : "m"(cpu_number));
    return (unsigned)value;
}
