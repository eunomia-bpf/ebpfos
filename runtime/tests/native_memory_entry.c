// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
struct native_memory_pair { unsigned long first, second; };
struct native_memory_node { struct native_memory_node *next; };
struct task_struct;
extern struct task_struct *bpf_task_acquire(struct task_struct *) __ksym;
extern void bpf_task_release(struct task_struct *) __ksym;
extern unsigned long native_memory_scalar(unsigned long) __ksym;
extern unsigned long native_memory_word(const unsigned long *) __ksym;
extern unsigned long native_memory_record(const struct native_memory_pair *) __ksym;
extern unsigned long native_memory_byte(const unsigned char *) __ksym;
extern unsigned long native_memory_oversized(const unsigned char *) __ksym;
extern unsigned long native_memory_variable(const unsigned char *, unsigned long) __ksym;
extern void native_memory_write(unsigned long *, unsigned long) __ksym;
extern unsigned long native_memory_atomic(const unsigned long *) __ksym;
extern unsigned long native_memory_pointer(const struct native_memory_node *) __ksym;
extern unsigned long native_memory_forward(const unsigned long *) __ksym;
extern unsigned long native_memory_protocol(unsigned long) __ksym;
extern unsigned long native_memory_parameter(const unsigned long *) __ksym;
extern unsigned long native_memory_user(const unsigned long *) __ksym;
extern unsigned long native_memory_size_role(const unsigned long *, unsigned long) __ksym;
extern unsigned long native_memory_limited(unsigned long) __ksym;
extern unsigned long native_memory_ignored(void *) __ksym;
extern unsigned long native_memory_unused_global(void *) __ksym;
extern unsigned long native_memory_mixed(const unsigned long *, void *) __ksym;
extern unsigned long native_memory_opaque_asm(void *) __ksym;
extern unsigned long native_memory_nested(const struct native_memory_pair *) __ksym;
extern unsigned long native_memory_chain_short(const unsigned char *) __ksym;
extern unsigned long native_memory_chain_past(const struct native_memory_pair *) __ksym;
extern unsigned long native_memory_chain_opaque(void *) __ksym;
extern unsigned long native_memory_chain_unknown(const unsigned long *) __ksym;
extern unsigned long native_memory_weak(const unsigned long *) __ksym;
extern unsigned long native_memory_chain_weak(const unsigned long *) __ksym;
unsigned long input;
SEC("syscall") int entry(void *ctx)
{
 unsigned long word = input ^ 0x55;
 unsigned char byte = input;
#if CASE == 0
 return native_memory_scalar(input);
#elif CASE == 1
 return native_memory_word(&word);
#elif CASE == 2
 struct native_memory_pair pair = {input, input + 9};
 return native_memory_record(&pair);
#elif CASE == 3
 return native_memory_byte(&byte);
#elif CASE == 4
 return native_memory_record((void *)&word);
#elif CASE == 5
 return native_memory_word((void *)0);
#elif CASE == 6
 return native_memory_oversized(&byte);
#elif CASE == 7
 return native_memory_variable(&byte, input);
#elif CASE == 8
 native_memory_write(&word, input); return 0;
#elif CASE == 9
 return native_memory_atomic(&word);
#elif CASE == 10
 struct native_memory_node node = {0};
 return native_memory_pointer(&node);
#elif CASE == 11
 return native_memory_forward(&word);
#elif CASE == 12
 return native_memory_protocol(input);
#elif CASE == 13
 return native_memory_parameter(&word);
#elif CASE == 14
 return native_memory_word((void *)input);
#elif CASE == 15
 return native_memory_user(&word);
#elif CASE == 16
 return native_memory_size_role((void *)&byte, 1);
#elif CASE == 17
 return native_memory_limited(8);
#elif CASE == 18
 return native_memory_limited(input & 7);
#elif CASE == 19
 return native_memory_unused_global((void *)0);
#elif CASE == 20
 return native_memory_mixed(&word, (void *)0);
#elif CASE == 21
 struct task_struct *task = bpf_task_acquire(bpf_get_current_task_btf());
 if (!task) return 0;
 int result = native_memory_unused_global(task);
 bpf_task_release(task);
 return result;
#elif CASE == 22
 return native_memory_opaque_asm((void *)0);
#elif CASE == 23
 return native_memory_ignored((void *)0);
#elif CASE == 24
 struct native_memory_pair pair = {input, input + 9};
 return native_memory_nested(&pair);
#elif CASE == 25
 return native_memory_nested((void *)&word);
#elif CASE == 26
 return native_memory_nested((void *)0);
#elif CASE == 27
 return native_memory_chain_short(&byte);
#elif CASE == 28
 struct native_memory_pair pair = {input, input + 9};
 return native_memory_chain_past(&pair);
#elif CASE == 29
 return native_memory_chain_opaque((void *)0);
#elif CASE == 30
 return native_memory_chain_unknown(&word);
#elif CASE == 31
 return native_memory_weak(&word);
#elif CASE == 32
 return native_memory_chain_weak(&word);
#endif
}
char LICENSE[] SEC("license") = "GPL";
