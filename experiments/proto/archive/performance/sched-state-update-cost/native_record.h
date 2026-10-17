/* SPDX-License-Identifier: GPL-2.0-only */
/* The unchanged native declaration from kernel/sched/cpufreq_schedutil.c.
 * Its complete size and every ordinary field offset are checked against BTF.
 * This is diagnostic storage, never registered as a CPU governor object. */
struct sugov_policy;
struct sugov_cpu {
 struct update_util_data update_util;
 struct sugov_policy *sg_policy;
 unsigned int cpu;
 bool iowait_boost_pending;
 unsigned int iowait_boost;
 u64 last_update;
 unsigned long util;
 unsigned long bw_min;
#ifdef CONFIG_NO_HZ_COMMON
 unsigned long saved_idle_calls;
#endif
};
