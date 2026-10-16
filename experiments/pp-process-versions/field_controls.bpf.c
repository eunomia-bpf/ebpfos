// SPDX-License-Identifier: GPL-2.0-only
/* Refusal controls only. None is installed or called by Linux. */
#ifdef PP_FIELD_SHORT_LAYOUT
struct vm_area_struct {unsigned long vm_flags;};
#else
#include "vma-types.h"
#endif
__attribute__((noinline)) int special_mapping_split(
 struct vm_area_struct *vma __attribute__((btf_decl_tag("arg:trusted"),btf_decl_tag("arg:nullable"))),
 unsigned long address)
{
#ifndef PP_FIELD_UNCHECKED_NULL
 if(!vma)return -22;
#endif
 return (vma->vm_flags&8)&&!(address&65535)?0:-22;
}
__attribute__((section("raw_tp/sys_enter"),used,optnone)) int load_root(void *context)
{
#ifdef PP_FIELD_FORGED_POINTER
 return special_mapping_split((void*)4096,0);
#else
 return special_mapping_split((void*)0,0);
#endif
}
char LICENSE[] __attribute__((section("license"),used))="GPL";
