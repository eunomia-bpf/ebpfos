// SPDX-License-Identifier: GPL-2.0-only
/* Two intentional policy exports, independently checked in one loaded graph. */
#include "vma-types.h"
#include "field_policy.h"
#define VMA_ARGUMENT __attribute__((btf_decl_tag("arg:trusted"),btf_decl_tag("arg:nullable")))
__attribute__((noinline)) int special_mapping_split(struct vm_area_struct *vma VMA_ARGUMENT,unsigned long address)
{
#ifdef COMPONENT_RESTRICT
 return pp_field_split(vma,address);
#else
 asm volatile(""::"r"(vma),"r"(address):"memory");return 0;
#endif
}
__attribute__((noinline)) int special_mapping_mremap(struct vm_area_struct *vma VMA_ARGUMENT)
{
#ifdef COMPONENT_RESTRICT
 return !vma||!(vma->vm_flags&8)?-22:0;
#else
 asm volatile(""::"r"(vma):"memory");return 0;
#endif
}
__attribute__((section("raw_tp/sys_enter"),used,optnone)) int load_root(void *context)
{return special_mapping_split((void *)0,0)+special_mapping_mremap((void *)0);}
char LICENSE[] __attribute__((section("license"),used))="GPL";
