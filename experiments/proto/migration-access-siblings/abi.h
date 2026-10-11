/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_ACCESS_SIBLINGS_ABI
#define MIGRATION_ACCESS_SIBLINGS_ABI
#include <linux/types.h>
enum operation { PARENT=1,CONTINUE,CLOSE,COPY,READ,WRITE };
enum { LAST_COMPLETION=1 };
struct shared_state { __u64 word0,word1,version,remaining,release_last; };
struct continuation { __u64 offset,delta,active; };
struct observations { __u64 operation,execution_cpu,returned,previous,acquired,released,deferred,writes,remaining_previous,selected_offset,count_release_previous; };
#endif
