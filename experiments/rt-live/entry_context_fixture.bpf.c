// SPDX-License-Identifier: GPL-2.0-only
/* Cold-link safety controls only. Never publish these synthetic bodies. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>

#ifndef RT_CONTEXT_CASE
#define RT_CONTEXT_CASE 0
#endif

/* RCU cases are cold eligibility controls. The diagnostic loader deliberately
 * uses implicit RCU; only the selected native export's reachable graph counts.
 * No control body is installed over a native function or executed bare.
 */
#if (RT_CONTEXT_CASE >= 7 && RT_CONTEXT_CASE <= 11) || RT_CONTEXT_CASE >= 14
struct task_struct { int pid; };
extern struct task_struct *find_task_by_vpid(int pid) __ksym;
extern struct task_struct *bpf_task_acquire(struct task_struct *task) __ksym;
extern void bpf_task_release(struct task_struct *task) __ksym;
extern void bpf_rcu_read_lock(void) __ksym;
extern void bpf_rcu_read_unlock(void) __ksym;
#if RT_CONTEXT_CASE >= 14
__noinline unsigned long global_implicit_rcu(int pid)
{
 return find_task_by_vpid(pid) != 0;
}
__noinline unsigned long global_transitive_rcu(int pid)
{
 return global_implicit_rcu(pid);
}
#endif
static __noinline unsigned long implicit_rcu(int pid)
{
 return find_task_by_vpid(pid) != 0;
}
#if RT_CONTEXT_CASE == 10
static long rcu_callback(__u32 index, void *context)
{
 return implicit_rcu(index + 1);
}
#endif
#endif

static __always_inline unsigned long restricted_helper(void)
{
 return bpf_ktime_get_ns();
}

#if RT_CONTEXT_CASE == 2
static __noinline unsigned long callee(unsigned long value)
{
 return value + restricted_helper();
}
#endif

#if RT_CONTEXT_CASE >= 3 && RT_CONTEXT_CASE <= 6
static long callback(__u32 index, void *context)
{
#if RT_CONTEXT_CASE == 4 || RT_CONTEXT_CASE == 6
 return restricted_helper() != index;
#else
 return index != 0;
#endif
}
#endif

#if RT_CONTEXT_CASE == 12
#define START_CONTRACT __attribute__((btf_decl_tag("arg:max:63")))
#else
#define START_CONTRACT
#endif
#if RT_CONTEXT_CASE == 13
#define RANGE_CONTRACT __attribute__((btf_decl_tag("arg:max:63")))
#else
#define RANGE_CONTRACT
#endif
/* A native scalar ABI alone supplies neither maximum. The diagnostic caller
 * satisfies both; cold binding must separately check each native generation.
 */
__noinline unsigned long randomize_page(unsigned long start START_CONTRACT,
                                       unsigned long range RANGE_CONTRACT)
{
#if RT_CONTEXT_CASE >= 14
 unsigned long result;
#if RT_CONTEXT_CASE == 16
 if (range)
  bpf_rcu_read_lock();
#elif RT_CONTEXT_CASE != 15
 bpf_rcu_read_lock();
#endif
#if RT_CONTEXT_CASE == 17
 result = global_transitive_rcu(start);
#else
 result = global_implicit_rcu(start);
#endif
#if RT_CONTEXT_CASE == 16
 if (range)
  bpf_rcu_read_unlock();
#elif RT_CONTEXT_CASE != 15
 bpf_rcu_read_unlock();
#endif
#if RT_CONTEXT_CASE == 18
 result += global_implicit_rcu(start + 1);
#endif
 return result + range;
#elif RT_CONTEXT_CASE == 7
 return (find_task_by_vpid(start) != 0) + range;
#elif RT_CONTEXT_CASE == 8
 struct task_struct *task;
 unsigned long result = 0;
 bpf_rcu_read_lock();
 bpf_rcu_read_lock();
 task = find_task_by_vpid(start);
 if (task)
  task = bpf_task_acquire(task);
 bpf_rcu_read_unlock();
 bpf_rcu_read_unlock();
 if (task) {
  result = 1;
  bpf_task_release(task);
 }
 return result + range;
#elif RT_CONTEXT_CASE == 9
 return implicit_rcu(start) + range;
#elif RT_CONTEXT_CASE == 10
 return start + bpf_loop(2, rcu_callback, 0, range);
#elif RT_CONTEXT_CASE == 1
 return start + range + restricted_helper();
#elif RT_CONTEXT_CASE == 2
 return callee(start) + range;
#elif RT_CONTEXT_CASE == 3 || RT_CONTEXT_CASE == 4
 return start + range + bpf_loop(2, callback, 0, 0);
#elif RT_CONTEXT_CASE == 5 || RT_CONTEXT_CASE == 6
 /* Unknown flags prevent stock loop inlining, retaining the function-address
  * edge. Eligibility follows it conservatively even when flags reject a call. */
 return start + range + bpf_loop(2, callback, 0, range);
#else
 return start + range;
#endif
}

SEC("syscall") int context_fixture(void *context)
{
 /* Every object contains the same disallowed helper in its diagnostic entry.
  * Cases 1, 2, 4 and 6 also reach it from the selected native export. */
#if RT_CONTEXT_CASE >= 14
 struct { __u64 pid, range; } *input = context;
 return randomize_page(input->pid, input->range) + implicit_rcu(input->pid);
#elif RT_CONTEXT_CASE >= 7 && RT_CONTEXT_CASE <= 11
 return randomize_page(1, 1) + implicit_rcu(1);
#else
 return randomize_page(0, 1) + restricted_helper();
#endif
}
char LICENSE[] SEC("license") = "GPL";
