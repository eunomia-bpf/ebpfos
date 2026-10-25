/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_NATIVE_MANAGER_H
#define RT_NATIVE_MANAGER_H
#include "../../../runtime/link/compiled/tracing_set.h"
#if defined(RT_PREPARE_TEST) || defined(RT_BUSYBOX_RANDOM) || defined(RT_BUSYBOX_OWNER) || defined(RT_BUSYBOX_PENDING)
#include "../../../runtime/link/compiled/program_batch.h"
#endif
#ifdef RT_BUSYBOX_MERGE
#define RT_ENTRY_COUNT 8
#elif defined(RT_BUSYBOX_LOAD)
#define RT_ENTRY_COUNT 6
#elif defined(RT_BUSYBOX_SCHED)
#define RT_ENTRY_COUNT 5
#elif defined(RT_BUSYBOX_SETUP) && !defined(RT_BUSYBOX_EXEC)
#define RT_ENTRY_COUNT 2
#else
#define RT_ENTRY_COUNT 3
#endif
#if defined(RT_BUSYBOX_WHEEL) && !defined(RT_PREPARE_TEST)
#define RT_SECONDARY_COUNT 4
#else
#define RT_SECONDARY_COUNT 3
#endif
struct rt_native_state {
 struct ebpfos_program_description description;
 struct ebpfos_program_attachment attachment;
 struct bpf_insn instructions[2048];
 struct bpf_func_info functions[64];
 struct bpf_ebpfos_field_access fields[128];
 unsigned count;
 unsigned next[8];
};
struct rt_native_request {unsigned operation,index,fd,epoch;int result;
#ifdef RT_MULTIPLE_COMPONENTS
 unsigned group;
#endif
#ifdef RT_STEPPED_UPDATE
 ebpfos_u64 token;
#endif
};
extern struct rt_native_state rt_native_state;
extern struct ebpfos_tracing_set rt_native_set;
int rt_native_manager(struct rt_native_request *);
#endif
