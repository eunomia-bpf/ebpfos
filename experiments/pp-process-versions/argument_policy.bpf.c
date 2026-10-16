// SPDX-License-Identifier: GPL-2.0-only
/* Admission controls only: constant-return bodies, never invoked natively.
 * The loader supplies values satisfying each declared contract. */
#ifdef PP_ARGUMENT_BUFFER
#include "vma-types.h"
__attribute__((noinline)) int special_mapping_split(
 struct vm_area_struct *vma __attribute__((btf_decl_tag("arg:sz:1"),btf_decl_tag("arg:nullable"))),
 unsigned long count)
{asm volatile(""::"r"(vma),"r"(count));return -22;}
#else
#ifndef PP_ARGUMENT_MAX
#define PP_ARGUMENT_MAX "0"
#endif
__attribute__((noinline)) int special_mapping_split(unsigned long vma,
 unsigned long address __attribute__((btf_decl_tag("arg:max:" PP_ARGUMENT_MAX))))
{asm volatile(""::"r"(vma),"r"(address));return -22;}
#endif
__attribute__((section("raw_tp/sys_enter"),used,optnone)) int load_root(void *context)
{return special_mapping_split(0,0);}
char LICENSE[] __attribute__((section("license"),used))="GPL";
