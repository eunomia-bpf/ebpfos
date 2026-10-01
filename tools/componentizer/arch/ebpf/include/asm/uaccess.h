/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_UACCESS_H
#define _ASM_EBPF_UACCESS_H
#include <linux/types.h>
extern bool ebpfos_access_ok(const void __user *, unsigned long)
  __attribute__((section(".ksyms")));
extern unsigned long ebpfos_copy_from_user(void *, const void __user *, unsigned long)
  __attribute__((section(".ksyms")));
extern unsigned long ebpfos_copy_to_user(void __user *, const void *, unsigned long)
  __attribute__((section(".ksyms")));
extern unsigned long ebpfos_clear_user(void __user *, unsigned long)
  __attribute__((section(".ksyms")));
extern long ebpfos_strncpy_from_user(char *, const char __user *, long)
  __attribute__((section(".ksyms")));
#define access_ok(ptr, len) ebpfos_access_ok((ptr), (len))
#define raw_copy_from_user(to, from, n) ebpfos_copy_from_user((to), (from), (n))
#define raw_copy_to_user(to, from, n) ebpfos_copy_to_user((to), (from), (n))
#define clear_user(to, n) ebpfos_clear_user((to), (n))
#define strncpy_from_user(to, from, n) ebpfos_strncpy_from_user((to), (from), (n))
#define get_user(value, ptr) \
({ __typeof__(*(ptr)) *out = &(value); \
   ebpfos_copy_from_user(out, (ptr), sizeof(*out)) ? -14 : 0; })
#define put_user(value, ptr) \
({ __typeof__(*(ptr)) tmp = (value); \
   ebpfos_copy_to_user((ptr), &tmp, sizeof(tmp)) ? -14 : 0; })
#endif
