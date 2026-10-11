/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_ACCESS_MAP_STORAGE_REUSE_ABI
#define MIGRATION_ACCESS_MAP_STORAGE_REUSE_ABI
#include <linux/types.h>
enum operation { PARENT=1,CONTINUE,CLOSE,COPY,READ,ENROLL,RELEASE };
enum flags { HOLD_ACCESS=1,SAVE_FIELDS=2 };
struct shared_state { __u64 word0,word1,version,remaining,reservation_active; };
struct continuation { __u64 offset,delta,active; };
struct hold_control { __u64 reached,release,done,timeouts; };
struct observations { __u64 operation,execution_cpu,returned,previous,acquired,released,deferred,writes,remaining_previous,selected_offset,observed_delta,count_release_previous,enrolled,enrollment_previous,active_observed,published,publication_attempted,cleanup_previous,cleanup_remaining,publication_key; __s64 map_status; };
#endif
