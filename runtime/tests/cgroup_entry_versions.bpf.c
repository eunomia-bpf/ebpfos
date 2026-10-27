// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
/* Scalar register bits confer no access to the native register frame.
 * Load roots supply zero; the native export ignores its incoming bits. */
__attribute__((__noinline__,optnone)) long __x64_sys_getpgid(unsigned long frame) { return 63001; }
__attribute__((__noinline__,optnone)) long __x64_sys_getsid(unsigned long frame) { return 63002; }
SEC("socket") int load_pgid(unsigned long *context) { return __x64_sys_getpgid(0); }
SEC("socket") int load_sid(unsigned long *context) { return __x64_sys_getsid(0); }
char LICENSE[] SEC("license") = "GPL";
