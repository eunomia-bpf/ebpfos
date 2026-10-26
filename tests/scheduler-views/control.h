/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SCHED_CONTROL_H
#define RT_SCHED_CONTROL_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct rt_sched_observation {
 __u64 expected_target, target, method;
 __u64 classes[5];
 __u32 calls, errors, order, tables_unchanged, task_is_stop;
 __u8 instruction[5];
};
#define RT_SCHED_OBSERVE _IOWR('C', 0x71, struct rt_sched_observation)
#define RT_SCHED_OBSERVE_UPDATE _IOWR('C', 0x72, struct rt_sched_observation)
#define RT_SCHED_OBSERVE_WAKEUP _IOWR('C', 0x73, struct rt_sched_observation)
#define RT_SCHED_OBSERVE_SELECT _IOWR('C', 0x74, struct rt_sched_observation)
#define RT_SCHED_OBSERVE_BALANCE _IOWR('C', 0x75, struct rt_sched_observation)
#define RT_SCHED_OBSERVE_PICK _IOWR('C', 0x76, struct rt_sched_observation)
#define RT_SCHED_OBSERVE_NEXT _IOWR('C', 0x77, struct rt_sched_observation)
struct rt_sched_interval_observation {
 struct rt_sched_observation binding;
 __u64 interval, tick_nsec;
 __u32 policy;
};
#define RT_SCHED_INTERVAL _IOWR('C', 0x78, struct rt_sched_interval_observation)
struct rt_sched_priority_observation {
 struct rt_sched_observation binding;
 __u64 deadline, returned_deadline, configured_runtime, configured_period;
 __u32 policy, deadline_matches, accounting_valid;
};
#define RT_SCHED_PRIORITY _IOWR('C', 0x79, struct rt_sched_priority_observation)
struct rt_sched_fair_observation {
 struct rt_sched_observation binding;
 __u64 rq, entity, exec_start, sum_exec_runtime;
 __u32 cpu, policy, accounting_valid, original_rq;
};
#define RT_SCHED_FAIR_UPDATE _IOWR('C', 0x7a, struct rt_sched_fair_observation)
#endif
