// SPDX-License-Identifier: GPL-2.0-only
// Shared measurement workload; no Linux body or native call site is rewritten.
#include "../s-composed-perf/slot-body.h"
struct ebpfos_component_irq_frame { unsigned long long args[12]; };
struct ebpfos_component_irq_frame keep_frame_btf;
__attribute__((noinline)) unsigned lk_slot_first(unsigned long long seed)
{
    return s_slot_mix(seed);
}
__attribute__((noinline)) unsigned lk_slot_second(unsigned long long seed)
{
    return s_slot_mix(seed) + 1;
}
