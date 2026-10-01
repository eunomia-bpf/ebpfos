/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_UACCESS_H
#define _ASM_EBPF_UACCESS_H
#include <linux/types.h>
#define INLINE_COPY_USER 1
extern u64 bpf_ebpfos_effect_current_handle(void)
  __attribute__((section(".ksyms")));
extern bool bpf_ebpfos_effect_access_ok(u64, u64, u32)
  __attribute__((section(".ksyms")));
extern unsigned long bpf_ebpfos_effect_copy_from_user(u64, void *, u32, u64)
  __attribute__((section(".ksyms")));
extern unsigned long bpf_ebpfos_effect_copy_to_user(u64, u64, const void *, u32)
  __attribute__((section(".ksyms")));
extern unsigned long ebpfos_clear_user(void __user *, unsigned long)
  __attribute__((section(".ksyms")));
extern long ebpfos_strncpy_from_user(char *, const char __user *, long)
  __attribute__((section(".ksyms")));
#define access_ok(ptr, len) bpf_ebpfos_effect_access_ok( \
  bpf_ebpfos_effect_current_handle(), (u64)(unsigned long)(ptr), (len))
#define raw_copy_from_user(to, from, n) bpf_ebpfos_effect_copy_from_user( \
  bpf_ebpfos_effect_current_handle(), (to), (n), (u64)(unsigned long)(from))
#define raw_copy_to_user(to, from, n) bpf_ebpfos_effect_copy_to_user( \
  bpf_ebpfos_effect_current_handle(), (u64)(unsigned long)(to), (from), (n))
#define clear_user(to, n) ebpfos_clear_user((to), (n))
#define strncpy_from_user(to, from, n) ebpfos_strncpy_from_user((to), (from), (n))
#define get_user(value, ptr) \
({ __typeof__(*(ptr)) *out = &(value); \
   raw_copy_from_user(out, (ptr), sizeof(*out)) ? -14 : 0; })
#define put_user(value, ptr) \
({ __typeof__(*(ptr)) tmp = (value); \
   raw_copy_to_user((ptr), &tmp, sizeof(tmp)) ? -14 : 0; })
#endif
