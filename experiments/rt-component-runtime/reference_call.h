/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_REFERENCE_CALL_H
#define RT_REFERENCE_CALL_H
struct rt_reference_hold { unsigned long long entered,stop,turns,timed_out;
#ifdef RT_REFERENCE_CONCURRENT
 unsigned long long cpu_entered[4],cpu_stop[4];
#endif
};
#ifdef RT_REFERENCE_VM
struct rt_vm_reference_state { unsigned long long total,exec,stack,data; };
struct rt_reference_call {
 struct rt_vm_reference_state block;
 unsigned long long flags;
 long long pages;
 unsigned int hold,before,after;
#ifdef RT_REFERENCE_STORAGE
 unsigned int retain;
#endif
};
#else
#include "pcpu_types.h"
struct rt_reference_call { struct pcpu_block_md block; unsigned int start,end,hold,before,after;
#ifdef RT_REFERENCE_PERCPU
 unsigned int cpu;
#endif
 };
extern struct pcpu_block_md rt_reference_owned;
extern struct pcpu_block_md_v2 rt_reference_owned_v2;
#endif
extern volatile struct rt_reference_hold rt_reference_hold;
#endif
