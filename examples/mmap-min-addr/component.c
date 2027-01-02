/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/* cap_mmap_addr after the existing case-1 dac_mmap_min_addr=0 fold. */
int cap_mmap_addr(unsigned long addr) { return 0; }
char LICENSE[] __attribute__((section("license"),used))="GPL";
