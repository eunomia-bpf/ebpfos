/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
/* Shared source for the native oracle and the intentional compiled variant.
 * VM_SHARED is an observed layout/flag contract of this Linux image.
 */
static __attribute__((always_inline)) inline int pp_field_split(
 struct vm_area_struct *vma,unsigned long address)
{
 if(!vma || !(vma->vm_flags&8))return -22;
 return (address&65535)?-22:0;
}
