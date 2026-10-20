// SPDX-License-Identifier: GPL-2.0-only
/* Verified negative fixture: native getegid has a 64-bit result. */
#define SEC(name) __attribute__((section(name),used))
__attribute__((noinline,optnone)) unsigned int __x64_sys_getegid(unsigned long unused)
{(void)unused;return 123;}
SEC("syscall") __attribute__((optnone)) int load(void *context)
{(void)context;return __x64_sys_getegid(0);}
char _license[] SEC("license")="GPL";
