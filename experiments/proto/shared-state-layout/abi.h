/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef SHARED_STATE_LAYOUT_ABI
#define SHARED_STATE_LAYOUT_ABI
#include <linux/types.h>
struct observations { __u64 before, after, returned, helper_calls, generation; };
struct wire_state { __u64 first, second, sum, calls; };
#endif
