// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <linux/bpf_operations.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>
#include <linux/sched.h>
#include <linux/completion.h>
#include <linux/delay.h>
#include <linux/kthread.h>
#include <linux/rcupdate.h>
#include <linux/sched/task.h>

struct native_call_node { unsigned long value; };
static struct native_call_node node = { 73 };
static unsigned long linux_sync_addr;
module_param(linux_sync_addr, ulong, 0400);
static DECLARE_COMPLETION(reader_ready);
static bool reader_active, call_started;
#define MEMORY_CONTRACT __attribute__((btf_decl_tag("native:memory_contract")))

/* Ordinary native entries: BTF is retained, but none is registered as a kfunc. */
__bpf_kfunc MEMORY_CONTRACT unsigned long native_call_sum(unsigned long a, unsigned long b,
                                        unsigned long c, unsigned long d,
                                        unsigned long e)
{
 return a * 7 + b * 11 + c * 13 + d * 17 + e * 19;
}
__bpf_kfunc unsigned long native_call_zero(void) { return 41; }
__bpf_kfunc MEMORY_CONTRACT unsigned long native_call_small(signed char a, unsigned short b)
{
 return (long)a * 7 + (unsigned long)b * 11;
}
__bpf_kfunc MEMORY_CONTRACT signed char native_call_byte(unsigned long value)
{
 return (signed char)(value ^ 0x80);
}
__bpf_kfunc unsigned long native_call_span(const unsigned char *data,
                                         unsigned long count)
{
 return data[count - 1];
}
__bpf_kfunc MEMORY_CONTRACT unsigned long native_call_bounded(
 const unsigned char *data, unsigned long count__sz)
{
 return count__sz ? data[count__sz - 1] : 0;
}
__bpf_kfunc void native_call_void(void) { barrier(); }
/* Load-only counterexamples: these consume resources without an argument. */
__bpf_kfunc void native_call_untracked_unlock(void) { rcu_read_unlock(); }
__bpf_kfunc void native_call_untracked_put(void) { put_task_struct(current); }
__bpf_kfunc MEMORY_CONTRACT struct native_call_node *native_call_pointer(unsigned long value)
{
 return value ? &node : NULL;
}
__bpf_kfunc MEMORY_CONTRACT unsigned long native_call_read(const struct native_call_node *p)
{
 return p->value;
}
__bpf_kfunc MEMORY_CONTRACT unsigned long native_call_task(const struct task_struct *task)
{
 return task->pid;
}

/* Registered functions must keep both hook and filter restrictions. */
__bpf_kfunc unsigned long native_call_other_hook(void) { return 99; }
__bpf_kfunc unsigned long native_call_filtered(void) { return 98; }
__bpf_kfunc unsigned long native_call_oracle(unsigned long value)
{
 return native_call_sum(value, value + 1, value ^ 0x55, value * 3, value >> 3);
}
static int rcu_reader(void *unused)
{
 rcu_read_lock();
 WRITE_ONCE(reader_active, true);
 complete(&reader_ready);
 while (!READ_ONCE(call_started)) cpu_relax();
 mdelay(50);
 WRITE_ONCE(reader_active, false);
 rcu_read_unlock();
 while (!kthread_should_stop()) msleep_interruptible(1);
 return 0;
}
static unsigned long observe_linux_sync(bool invoke)
{
 struct task_struct *reader;
 unsigned long active;
 if (!linux_sync_addr || !cpu_online(1)) return 2;
 reinit_completion(&reader_ready);
 WRITE_ONCE(call_started, false);
 reader = kthread_create(rcu_reader, NULL, "native-call-rcu");
 if (IS_ERR(reader)) return 3;
 kthread_bind(reader, 1);
 wake_up_process(reader);
 wait_for_completion(&reader_ready);
 WRITE_ONCE(call_started, true);
 if (invoke) ((void (*)(void))linux_sync_addr)();
 active = READ_ONCE(reader_active);
 kthread_stop(reader);
 return active;
}
__bpf_kfunc unsigned long native_call_linux_wait(void) { return observe_linux_sync(true); }
__bpf_kfunc unsigned long native_call_linux_skip(void) { return observe_linux_sync(false); }
BTF_KFUNCS_START(native_call_trace_ids)
BTF_ID_FLAGS(func, native_call_other_hook)
BTF_KFUNCS_END(native_call_trace_ids)
BTF_ID_LIST(native_call_filtered_id)
BTF_ID(func, native_call_filtered)
BTF_KFUNCS_START(native_call_syscall_ids)
BTF_ID_FLAGS(func, native_call_filtered)
BTF_ID_FLAGS(func, native_call_oracle)
BTF_ID_FLAGS(func, native_call_linux_wait, KF_SLEEPABLE)
BTF_ID_FLAGS(func, native_call_linux_skip, KF_SLEEPABLE)
BTF_KFUNCS_END(native_call_syscall_ids)
static u32 filtered_id;
static int deny(const struct bpf_prog *prog, u32 id)
{
 return id == filtered_id ? -EACCES : 0;
}
static const struct btf_kfunc_id_set trace_set = {
 .owner = THIS_MODULE, .set = &native_call_trace_ids,
};
static const struct btf_kfunc_id_set syscall_set = {
 .owner = THIS_MODULE, .set = &native_call_syscall_ids, .filter = deny,
};
static int __init native_call_init(void)
{
 int rc;
 filtered_id = btf_module_type_id(THIS_MODULE, native_call_filtered_id[0]);
 if (!filtered_id) return -EINVAL;
 rc = register_btf_kfunc_id_set(BPF_PROG_TYPE_TRACING, &trace_set);
 if (!rc) rc = register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL, &syscall_set);
 return rc;
}
static void __exit native_call_exit(void) {}
module_init(native_call_init);
module_exit(native_call_exit);
MODULE_LICENSE("GPL");
