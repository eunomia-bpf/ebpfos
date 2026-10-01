/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_IO_H
#define _ASM_EBPF_IO_H
/* Direct device I/O is outside a pipe component's authority. These imports
 * keep generic header inlines typed; the pipe package must not request them. */
extern void ebpfos_writel(unsigned int, volatile void *)
  __attribute__((section(".ksyms")));
extern unsigned int ebpfos_readl(const volatile void *)
  __attribute__((section(".ksyms")));
#define writel(value, addr) ebpfos_writel((value), (addr))
#define readl(addr) ebpfos_readl(addr)
/* Physical memory is a foreign resource; preserve the native import type. */
extern void *xlate_dev_mem_ptr(phys_addr_t);
extern void unxlate_dev_mem_ptr(phys_addr_t, void *);
#endif
