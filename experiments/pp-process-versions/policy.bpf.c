// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef SPLIT_RESULT
#define SPLIT_RESULT -22
#endif
/* Erased, unused pointer: exactly the scalar-input case accepted by RT.
 * Version zero is the original special_mapping_split body in mm/mmap.c.
 * Version one is a split-permitting policy for the fixture's private pages.
 * It is never installed on Linux special mappings (vDSO/VVAR). */
#ifndef RETURN_TYPE
#define RETURN_TYPE int
#endif
__attribute__((noinline)) RETURN_TYPE special_mapping_split(unsigned long vma,unsigned long addr)
{asm volatile(""::"r"(vma),"r"(addr));
#ifdef USE_HELPER
return bpf_get_current_pid_tgid();
#else
return SPLIT_RESULT;
#endif
}
SEC("raw_tp/sys_enter") __attribute__((optnone)) int load_root(void *context)
{return special_mapping_split(0,0);}
char LICENSE[] SEC("license")="GPL";
