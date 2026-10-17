/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_ACCESS_PARTIAL_GROUP_ABI
#define MIGRATION_ACCESS_PARTIAL_GROUP_ABI
#include <linux/types.h>
enum operation { PARENT=1,CONTINUE,CLOSE,COPY,READ };
enum { TRY_SECOND=1,RELEASE_GROUP=2,DROP_FAILED=4,ACTIVE=4 };
struct shared_state { __u64 word0,word1,version,remaining,reservation_active; };
struct continuation { __u64 offset,delta,active; };
struct observations { __u64 operation,execution_cpu,returned,previous,acquired,released,deferred,writes; __s64 map_status; __u64 published,remaining_previous,count_release_previous; };
#endif
