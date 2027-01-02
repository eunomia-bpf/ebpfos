// SPDX-License-Identifier: GPL-2.0-only OR MIT
// One native GS pointer result and balanced scalar updates of its pointee.
// The offset comes from the selected image's task_struct BTF.
#ifndef TASK_FIELD_OFFSET
#error TASK_FIELD_OFFSET must name the selected pagefault_disabled field
#endif
extern void *current_task __attribute__((section(".data..percpu..hot..current_task")));
struct instruction_io {
    unsigned long seed;
    unsigned before, inside, restored, errors;
    unsigned long reserved[5];
};
__attribute__((noinline)) unsigned store_test(struct instruction_io *io)
{
    if (!io) return 0;
    unsigned long address;
    asm volatile("movq %%gs:%1,%0" : "=r"(address) : "m"(current_task));
    volatile unsigned *counter = (void *)((char *)address + TASK_FIELD_OFFSET);
    unsigned before = *counter;
    *counter = before + 1;
    asm volatile("" : : : "memory");
    unsigned inside = *counter;
    *counter = inside - 1;
    asm volatile("" : : : "memory");
    unsigned restored = *counter;
    io->before = before;
    io->inside = inside;
    io->restored = restored;
    io->errors = (inside != before + 1) || (restored != before);
    return (unsigned)io->seed ^ inside;
}
