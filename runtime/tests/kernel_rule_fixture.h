/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef L6_FIXTURE_H
#define L6_FIXTURE_H
#include <linux/types.h>
#define L6_STEP 0x600
#define L6_QUIESCENT 0x601
#define L6_PREPARE 0x602
#define L6_ASYNC 0x603
#define L6_ID 0x604
#define L6_COST 0x605
#define L6_ORPHAN 0x606
#define L6_INNER 0x607
#define L6_CURRENT 0x608
#define L6_RESERVED 0x609
#define L6_WORK_PREPARE 0x60a
#define L6_WORK_RUN 0x60b
#define L6_TIMER_PREPARE 0x60c
#define L6_TIMER_RUN 0x60d
#define L6_SHARED_STEP 0x60e
#define L6_SHARED_QUIESCENT 0x60f
#define L6_CASCADE_PREPARE 0x610
#define L6_CASCADE_ORPHAN 0x611
#define L6_PLT_CALL 0x620
#define L6_PLT_SAMPLE 0x621
#define L6_PLT_CONTEXT 0x622
#define L6_PLT_INFO 0x623
#define L6_PLT_UNRELATED 0x624
#define L6_PLT_CODE 0x625
#define L6_PLT_HOLD 0x626
#define L6_PLT_STACK 0x627
#define L6_PLT_FILE 0x628
#define L6_PLT_WORK 0x629
#define L6_PLT_WORK_STATS 0x62a
#define L6_PLT_OTHER_CALL 0x62b
#define L6_PLT_OTHER_CODE 0x62c
struct l6_plt_work {
 __u64 iterations, calls, wrong, flags, token, ns, execution;
 __u64 instructions, enabled, running, native_calls, selected_calls, other_calls;
 __s32 expected; __u32 kind; __s32 perf_error;
};
struct l6_plt_work_payload { __u64 iterations; __s32 expected; __u32 kind; };
struct l6_plt_file {
 __s32 fd; __u32 token;
 __u64 method_offset, identity, table, method, binding, inode, device, file_bytes;
};
#define L6_PLT_STACK_BYTES 32768
struct l6_plt_code { __u64 entry_address, jump_address; __u32 token; __s32 error; unsigned char entry[16], jump[512]; };
struct l6_plt_range { __u64 start, end, pages4k, pages2m, pages1g, first_pfn; };
struct l6_plt_info {
 __u64 task_bytes, mm_bytes, private_task_binding_bytes, private_root;
 struct l6_plt_range text, direct, target;
};
struct l6_plt_sample {
 __u64 iterations, ns, instructions, result, wrong;
 __u64 enabled, running;
 __u64 softirq_calls, softirq_wrong, softirq_context;
 __u64 kthread_calls, kthread_wrong, kthread_context;
 __s32 perf_error;__u32 token;
};
struct l6_cost {
 __u64 native_ns, cached_ns, iterations, result;
 __u64 native_cycles, cached_cycles, native_instructions, cached_instructions;
 __u64 native_enabled, native_running, cached_enabled, cached_running;
 __u64 order;
 __u64 bound_fields;
};
#endif
