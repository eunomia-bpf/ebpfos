// SPDX-License-Identifier: GPL-2.0-only
/* Intentional private-address-space policy. The real VMA stays typed;
 * no probe helper or integer-to-pointer conversion supplies its fields.
 * A null loader call reaches the same independently verified global body.
 */
#include "vma-types.h"
#include "field_policy.h"
__attribute__((noinline)) int special_mapping_split(
 struct vm_area_struct *vma __attribute__((btf_decl_tag("arg:trusted"),btf_decl_tag("arg:nullable"))),
 unsigned long address)
{
 return pp_field_split(vma,address);
}
__attribute__((section("raw_tp/sys_enter"),used,optnone)) int load_root(void *context)
{return special_mapping_split((void *)0,0);}
char LICENSE[] __attribute__((section("license"),used))="GPL";
