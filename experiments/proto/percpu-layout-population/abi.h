/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef PERCPU_LAYOUT_POPULATION_ABI
#define PERCPU_LAYOUT_POPULATION_ABI
#include <linux/types.h>
struct observations {
 __u64 writer_before, writer_after, writer_return, reader_counter, reader_return;
 __u64 writer_generation, reader_generation, writer_calls, reader_calls, migrations;
 __u64 execution_cpu;
};
struct wire_state { __u64 first, second, sum, calls; };
#endif
