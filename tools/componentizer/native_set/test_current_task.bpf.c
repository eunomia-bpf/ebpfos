// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#define SEC(name) __attribute__((section(name),used))
#define __ksym __attribute__((section(".ksyms")))
static struct task_struct *(*bpf_get_current_task_btf)(void)=(void *)BPF_FUNC_get_current_task_btf;
extern struct task_struct *get_current(void) __ksym;
SEC("syscall") int compare_current(void *unused)
{
 void *native=get_current();
 struct task_struct *stock=bpf_get_current_task_btf();
 if(!native)return 1;
 if(!stock)return 2;
 return native!=stock?3:0;
}
char _license[] SEC("license")="GPL";
