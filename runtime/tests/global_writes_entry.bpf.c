// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef CASE
#define CASE 0
#endif
extern volatile int panic_timeout __ksym;
extern volatile int console_printk[4] __ksym;
extern const char linux_banner[] __ksym;
extern _Bool ioapic_is_disabled __ksym;
extern char *saved_command_line __ksym;
extern unsigned long long jiffies_64 __ksym;

#if CASE == 10
__attribute__((noinline)) int reader(volatile int *pointer
 __attribute__((btf_decl_tag("arg:readonly"), btf_decl_tag("arg:nonnull"))))
{
 return *pointer;
}
#endif

#if CASE == 3
__attribute__((noinline)) int writer(void)
{
 panic_timeout=17;
 return 0;
}
__attribute__((btf_decl_tag("write:kernel_global:panic_timeout:0:4")))
#endif
SEC("syscall") int entry(void *ctx)
{
#if CASE == 0 || CASE == 2
 int old=panic_timeout;
 panic_timeout=17;
 int value=panic_timeout;
 panic_timeout=old;
 return value;
#elif CASE == 1
 int old=console_printk[3];
 console_printk[3]=17;
 int value=console_printk[3];
 console_printk[3]=old;
 return value;
#elif CASE == 3
 return writer();
#elif CASE == 4
 ((volatile int *)&panic_timeout)[2]=17;
#elif CASE == 5
 ((volatile char *)linux_banner)[0]=17;
#elif CASE == 6
 ioapic_is_disabled=1;
#elif CASE == 7
 saved_command_line=0;
#elif CASE == 8
 int stack;
 jiffies_64=(unsigned long)&stack;
#elif CASE == 9
 panic_timeout=17;
#elif CASE == 10
 (void)reader(&panic_timeout);
 return 11;
#endif
 return 0;
}
char LICENSE[] SEC("license")="GPL";
