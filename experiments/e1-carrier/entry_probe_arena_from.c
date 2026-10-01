/* SPDX-License-Identifier: GPL-2.0 */
#include "pipe_shim.h"
#include "arena_entry.h"
static long (*bpf_copy_from_user)(void *, unsigned int, const void *) = (void *)148;
SEC("syscall") int e1_copy_from_user_arena(void *ctx)
{
    void __arena *page = e1_alloc(1);
    if (!page) return -1;
    unsigned long addr = (unsigned long)page;
    asm volatile("" : "+r"(addr));
    return bpf_copy_from_user((void *)addr, 16, (const void *)1);
}
char _license[] SEC("license") = "GPL";
