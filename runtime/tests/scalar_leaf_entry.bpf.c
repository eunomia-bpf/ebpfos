// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Verification/load anchors; the entry link targets the named subprograms. */
extern long __x64_sys_getpgid(unsigned long);
extern long __x64_sys_getsid(unsigned long);
#define SEC(name) __attribute__((section(name), used))
SEC("component/__x64_sys_getpgid") int load_pgid(unsigned long *context) { return __x64_sys_getpgid(0); }
SEC("component/__x64_sys_getsid") int load_sid(unsigned long *context) { return __x64_sys_getsid(0); }
char LICENSE[] SEC("license") = "GPL";
