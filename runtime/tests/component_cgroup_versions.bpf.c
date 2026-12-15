// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic syscall versions; no authority to dereference the register frame. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef FIRST
#define FIRST 63001
#endif
#ifndef SECOND
#define SECOND 63002
#endif
#ifdef CROSS_ENTRY
__attribute__((__noinline__,optnone)) long __x64_sys_getsid(unsigned long frame) { return SECOND; }
static long check_sid(unsigned long index, void *context)
{
 return __x64_sys_getsid(0) != SECOND;
}
static __attribute__((__noinline__,optnone)) long nested(long value)
{
 if (__x64_sys_getsid(0) != SECOND || bpf_loop(1, check_sid, (void *)0, 0) != 1)
  return -1;
 return __x64_sys_getsid(0) == SECOND ? value : -1;
}
#elif defined(EXTERNAL)
extern long schedule_timeout(long) __ksym;
static __attribute__((__noinline__,optnone)) long nested(long value) { return schedule_timeout(value); }
#elif defined(REGISTERED)
extern void bpf_rcu_read_lock(void) __ksym;
extern void bpf_rcu_read_unlock(void) __ksym;
static __attribute__((__noinline__,optnone)) long nested(long value)
{
 bpf_rcu_read_lock();
 bpf_rcu_read_unlock();
 return value;
}
#elif defined(UNLOCK)
extern void console_unlock(void) __ksym;
static __attribute__((__noinline__,optnone)) long nested(long value)
{
 console_unlock();
 return value;
}
#elif defined(FIELD) || defined(FIELD_PAIR)
struct task_struct { int pid; int tgid; } __attribute__((preserve_access_index));
static __attribute__((__noinline__)) long nested(long value)
{
 volatile struct task_struct *task = bpf_get_current_task_btf();
 task->pid = task->pid;
 return value;
}
#elif defined(UNAUDITED)
extern unsigned int get_random_u32(void) __ksym;
static __attribute__((__noinline__,optnone)) long nested(long value)
{
 get_random_u32();
 get_random_u32();
 return value;
}
#elif defined(HELPER)
static __attribute__((__noinline__,optnone)) long nested(long value)
{
 return bpf_ktime_get_ns() ? value : -1;
}
#elif defined(NESTED)
static __attribute__((__noinline__,optnone)) long nested(long value) { return value; }
#else
#define nested(value) (value)
#endif
__attribute__((__noinline__,optnone)) long __x64_sys_getpgid(unsigned long frame) { return nested(FIRST); }
#ifdef FIELD_PAIR
#ifdef TAGGED_WRITER
__attribute__((btf_decl_tag("component.write/init_task/pid")))
#endif
static __attribute__((__noinline__)) long second_writer(long value)
{
 volatile struct task_struct *task = bpf_get_current_task_btf();
 task->tgid = task->tgid;
 task->pid = task->pid;
 return nested(value);
}
__attribute__((__noinline__,optnone)) long __x64_sys_getsid(unsigned long frame) { return second_writer(SECOND); }
#elif !defined(CROSS_ENTRY)
__attribute__((__noinline__,optnone)) long __x64_sys_getsid(unsigned long frame) { return nested(SECOND); }
#endif
SEC("component/__x64_sys_getpgid") int load_pgid(unsigned long *context) { return __x64_sys_getpgid(0); }
SEC("component/__x64_sys_getsid") int load_sid(unsigned long *context) { return __x64_sys_getsid(0); }
#ifdef DISCOVER_COMPONENT
/* A source declaration supplies the two-method diagnostic component seed. */
struct component_syscall_ops {long (*pgid)(unsigned long);long (*sid)(unsigned long);};
static const struct component_syscall_ops component_syscall_operations __attribute__((used)) = {
 .pgid = __x64_sys_getpgid, .sid = __x64_sys_getsid,
};
#endif
char LICENSE[] SEC("license") = "GPL";
