// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
struct native_call_node { unsigned long value; };
extern unsigned long native_call_sum(unsigned long, unsigned long, unsigned long,
                                     unsigned long, unsigned long) __ksym;
extern unsigned long native_call_zero(void) __ksym;
extern unsigned long native_call_small(signed char, unsigned short) __ksym;
extern signed char native_call_byte(unsigned long) __ksym;
#if CASE == 18
extern unsigned long native_call_span(const unsigned char *, unsigned long)
 __attribute__((btf_decl_tag("native:memory_contract"))) __ksym;
#else
extern unsigned long native_call_span(const unsigned char *, unsigned long) __ksym;
#endif
extern unsigned long native_call_bounded(const unsigned char *, unsigned long) __ksym;
extern void native_call_void(void) __ksym;
extern void native_call_untracked_unlock(void) __ksym;
extern void native_call_untracked_put(void) __ksym;
extern void bpf_rcu_read_lock(void) __ksym;
extern void bpf_rcu_read_unlock(void) __ksym;
extern struct native_call_node *native_call_pointer(unsigned long) __ksym;
extern unsigned long native_call_read(const struct native_call_node *) __ksym;
extern unsigned long native_call_other_hook(void) __ksym;
extern unsigned long native_call_filtered(void) __ksym;
extern unsigned long native_call_oracle(unsigned long) __ksym;
extern unsigned long native_call_linux_wait(void) __ksym;
extern unsigned long native_call_linux_skip(void) __ksym;
extern void *__kmalloc_noprof(unsigned long, unsigned int) __ksym;
struct task_struct;
extern struct task_struct *bpf_task_acquire(struct task_struct *) __ksym;
extern void bpf_task_release(struct task_struct *) __ksym;
extern unsigned long native_call_task(const struct task_struct *) __ksym;
unsigned long input;
#if CASE == 35 || CASE == 36
volatile unsigned int native_index = 1;
#endif
#if CASE == 24 || CASE == 29
__attribute__((noinline)) int inner_resource_call(void)
{
 native_call_untracked_put();
 return 17;
}
#elif CASE == 25 || CASE == 30
__attribute__((noinline)) int inner_resource_call(void)
{
 native_call_untracked_unlock();
 return 17;
}
#elif CASE == 26 || CASE == 28
__attribute__((noinline)) int inner_resource_call(void)
{
 return native_call_zero();
}
#elif CASE == 27
__attribute__((noinline)) int pure_global(unsigned long value)
{
 asm volatile("" : : "r"(value) : "memory");
 return 17;
}
#endif
#if CASE == 28 || CASE == 29 || CASE == 30
__attribute__((noinline)) int middle_resource_call(void)
{
 return inner_resource_call();
}
#endif
#if CASE == 31 || CASE == 32
static long native_callback(unsigned long index, void *context)
{
#if CASE == 31
 native_call_untracked_put();
#else
 native_call_zero();
#endif
 return 0;
}
__attribute__((noinline)) int callback_global(void)
{
 bpf_loop(1, native_callback, (void *)0, 0);
 return 17;
}
#endif
#if CASE == 35
__attribute__((btf_decl_tag("bpf:stack-args:0:0:64:8")))
#endif
SEC("syscall") int entry(void *ctx)
{
#if CASE == 35 || CASE == 36
 /* The fixture controls the actual index; its volatile reload deliberately
  * loses the numeric bound, as an opaque native result does in real source.
  * The ordinary BPF arm carries no native frame declaration.
  */
 volatile unsigned long values[4] = { 11, 23, 37, 41 };
 native_index = input & 3;
 values[native_index] = input;
 return values[native_index] == input ? 17 : 0;
#elif CASE == 33 || CASE == 34
#if CASE == 33
 typedef __u32 word;
#else
 typedef __u64 word;
#endif
 /* Keep the allocation inside this short-lived guest fixture. Offset one
  * exercises an actual unaligned native address, within one cache line.
  */
 volatile unsigned char *bytes = __kmalloc_noprof(32, 0);
 if (!bytes) return 0;
#pragma clang loop unroll(full)
 for (unsigned i = 0; i < 32; ++i) bytes[i] = 0xa5;
 volatile word *slot = (volatile word *)(bytes + 1);
 word expected = (word)input, desired = expected + 1;
 *slot = expected;
 word first = __sync_val_compare_and_swap(slot, expected, desired);
 word second = __sync_val_compare_and_swap(slot, expected, expected + 2);
 if (first != expected || second != desired || *slot != desired) return 1;
 if (bytes[0] != 0xa5) return 2;
#pragma clang loop unroll(full)
 for (unsigned i = 1 + sizeof(word); i < 32; ++i)
  if (bytes[i] != 0xa5) return 3;
 return 17;
#elif CASE == 0 || CASE == 5
 return native_call_sum(input, input + 1, input ^ 0x55, input * 3, input >> 3);
#elif CASE == 1
 return native_call_zero();
#elif CASE == 2
 return native_call_small((signed char)input, (unsigned short)(input >> 5));
#elif CASE == 3
 native_call_void();
 return 17;
#elif CASE == 4
 return native_call_oracle(input);
#elif CASE == 6
 return native_call_other_hook();
#elif CASE == 7
 return native_call_read((void *)input);
#elif CASE == 8 || CASE == 9
 struct native_call_node *p = native_call_pointer(input);
 if (!p) return 0;
#if CASE == 8
 p->value = 12;
 return 0;
#else
 return p->value;
#endif
#elif CASE == 10
 unsigned long local = input;
 return native_call_sum((unsigned long)&local, 2, 3, 4, 5);
#elif CASE == 11
 return native_call_filtered();
#elif CASE == 12 || CASE == 13
 struct task_struct *task = bpf_task_acquire(bpf_get_current_task_btf());
 if (!task) return 0;
#if CASE == 12
 unsigned long result = native_call_task(task);
#else
 unsigned long result = 17;
#endif
 bpf_task_release(task);
 return result;
#elif CASE == 14
 return native_call_byte(input);
#elif CASE == 15 || CASE == 18
 const unsigned char one[1] = { 7 };
 return native_call_span(one, 2);
#elif CASE == 16
 const unsigned char data[2] = { 7, 9 };
 return native_call_bounded(data, input & 1 ? 2 : 0);
#elif CASE == 17
 const unsigned char one[1] = { 7 };
 return native_call_bounded(one, 2);
#elif CASE == 19
 struct native_call_node *p = native_call_pointer(input);
 return p ? native_call_read(p) : 0;
#elif CASE == 20
 return native_call_linux_wait();
#elif CASE == 21
 return native_call_linux_skip();
#elif CASE == 22
 bpf_rcu_read_lock();
 native_call_untracked_unlock();
 bpf_rcu_read_unlock();
 return 0;
#elif CASE == 23
 struct task_struct *task = bpf_task_acquire(bpf_get_current_task_btf());
 if (!task) return 0;
 native_call_untracked_put();
 bpf_task_release(task);
 return 0;
#elif CASE == 24
 struct task_struct *task = bpf_task_acquire(bpf_get_current_task_btf());
 if (!task) return 0;
 int value = inner_resource_call();
 bpf_task_release(task);
 return value;
#elif CASE == 25
 bpf_rcu_read_lock();
 int value = inner_resource_call();
 bpf_rcu_read_unlock();
 return value;
#elif CASE == 26
 return inner_resource_call();
#elif CASE == 27
 struct task_struct *task = bpf_task_acquire(bpf_get_current_task_btf());
 if (!task) return 0;
 int value = pure_global(input);
 bpf_task_release(task);
 return value;
#elif CASE == 28
 return middle_resource_call();
#elif CASE == 29
 struct task_struct *task = bpf_task_acquire(bpf_get_current_task_btf());
 if (!task) return 0;
 int value = middle_resource_call();
 bpf_task_release(task);
 return value;
#elif CASE == 30
 bpf_rcu_read_lock();
 int value = middle_resource_call();
 bpf_rcu_read_unlock();
 return value;
#elif CASE == 31
 struct task_struct *task = bpf_task_acquire(bpf_get_current_task_btf());
 if (!task) return 0;
 int value = callback_global();
 bpf_task_release(task);
 return value;
#elif CASE == 32
 return callback_global();
#endif
}
char LICENSE[] SEC("license") = "GPL";
