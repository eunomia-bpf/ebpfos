// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <linux/types.h>
struct ev_merge_stats {
 __u64 calls,read_failed,shared,unequal,shared_false,returned_true,populated_shared,populated_false,small_populated,small_false,large_populated,large_false,single_user,multi_user,single_false,multi_false,other_user;
};
