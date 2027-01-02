// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#define SIDE_ENTRY __attribute__((noinline))
#include "side_fields_functions.h"
SEC("component/rt_side_add") int add(unsigned long *ctx){return rt_side_add(ctx[0]);}
SEC("component/rt_side_read") int read_value(unsigned long *ctx){return rt_side_read(ctx[0]);}
char LICENSE[] SEC("license")="GPL";
