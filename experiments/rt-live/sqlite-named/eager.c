// SPDX-License-Identifier: GPL-2.0
/* mmap's original wrapper plus the previously studied read-only shared
 * MAP_POPULATE policy. Linux retains validation, mapping and population. */
#include <linux/errno.h>
#include <linux/syscalls.h>
#include <linux/mm.h>
#include <linux/mman.h>

SYSCALL_DEFINE6(mmap, unsigned long, addr, unsigned long, len,
               unsigned long, prot, unsigned long, flags,
               unsigned long, fd, unsigned long, off)
{
    if (off & ~PAGE_MASK)
        return -EINVAL;
    if (prot == PROT_READ && flags == MAP_SHARED)
        flags |= MAP_POPULATE;
    return ksys_mmap_pgoff(addr, len, prot, flags, fd, off >> PAGE_SHIFT);
}
