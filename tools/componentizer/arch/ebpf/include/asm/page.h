/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_PAGE_H
#define _ASM_EBPF_PAGE_H
#define PAGE_SHIFT 12
#define PAGE_SIZE (1UL << PAGE_SHIFT)
#define PAGE_MASK (~(PAGE_SIZE - 1))
struct page;
typedef struct page *pgtable_t;
typedef struct { unsigned long val; } pgprot_t;
typedef struct { unsigned long val; } pgd_t;
typedef struct { unsigned long val; } pte_t;
typedef struct { unsigned long val; } pmd_t;
typedef struct { unsigned long val; } pud_t;
typedef struct { unsigned long val; } p4d_t;
#define pgprot_val(x) ((x).val)
#define pgd_val(x) ((x).val)
#define pte_val(x) ((x).val)
#define __pgprot(x) ((pgprot_t){ (x) })
#define __pgd(x) ((pgd_t){ (x) })
#define __pte(x) ((pte_t){ (x) })
extern struct page *ebpfos_virt_to_page(const void *)
  __attribute__((section(".ksyms")));
extern unsigned long ebpfos_page_to_pfn(const struct page *)
  __attribute__((section(".ksyms")));
extern struct page *ebpfos_pfn_to_page(unsigned long)
  __attribute__((section(".ksyms")));
extern void *ebpfos_phys_to_virt(unsigned long)
  __attribute__((section(".ksyms")));
extern void ebpfos_clear_page(void *)
  __attribute__((section(".ksyms")));
extern unsigned long ebpfos_virt_to_phys(const void *)
  __attribute__((section(".ksyms")));
extern unsigned long ebpfos_page_to_phys(const struct page *)
  __attribute__((section(".ksyms")));
extern void ebpfos_copy_page(void *, const void *)
  __attribute__((section(".ksyms")));
#define virt_to_page(addr) ebpfos_virt_to_page(addr)
#define page_to_pfn(page) ebpfos_page_to_pfn(page)
#define pfn_to_page(pfn) ebpfos_pfn_to_page(pfn)
#define __va(addr) ebpfos_phys_to_virt(addr)
#define clear_page(addr) ebpfos_clear_page(addr)
#define copy_page(to, from) ebpfos_copy_page((to), (from))
#define copy_user_page(to, from, vaddr, page) ebpfos_copy_page((to), (from))
#define __pa(addr) ebpfos_virt_to_phys(addr)
#define page_to_phys(page) ebpfos_page_to_phys(page)
#include <asm-generic/getorder.h>
#endif
