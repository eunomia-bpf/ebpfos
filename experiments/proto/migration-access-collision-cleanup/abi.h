/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_ACCESS_COLLISION_CLEANUP_ABI
#define MIGRATION_ACCESS_COLLISION_CLEANUP_ABI
#include <linux/types.h>
enum operation { PARENT=1,CONTINUE,CLOSE,COPY,READ,ENROLL,RELEASE };
enum flags { EXCLUSIVE_INSERT=1,HOLD_RESERVATION=2,SAME_KEY=4,DELETE_ON_FAILURE=8 };
struct shared_state { __u64 word0,word1,version,remaining,reservation_active; };
struct continuation { __u64 offset,delta,active; };
struct hold_control { __u64 reached,release,done,timeouts; };
struct observations { __u64 operation,execution_cpu,returned,previous,acquired,released,deferred,writes,remaining_previous,selected_offset,count_release_previous,enrolled,enrollment_previous,active_observed,published,publication_attempted,cleanup_previous,cleanup_remaining,publication_key,publication_flags,deletion_attempted,deletion_key; __s64 map_status,delete_status; };
#endif
