/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_ACCESS_CAPACITY_ABI
#define MIGRATION_ACCESS_CAPACITY_ABI
#include <linux/types.h>
enum operation { PARENT=1,CONTINUE,CLOSE,COPY,READ };
enum { GUARD_CAPACITY=1,ACTIVE=4,PACKED_MASK=255 };
struct shared_state { __u64 word0,word1,version; };
struct continuation { __u64 offset,delta,active; };
struct observations { __u64 operation,execution_cpu,returned,previous,acquired,released,deferred,writes; };
#endif
