/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_ACCESS_OVERLAPPING_SUBMISSIONS_ABI
#define MIGRATION_ACCESS_OVERLAPPING_SUBMISSIONS_ABI
#include <linux/types.h>
enum operation { PARENT=1,CONTINUE,CLOSE,COPY,READ,ENROLL,RELEASE,CANCEL };
enum flags { PER_SUBMISSION=1,HOLD_PUBLICATION=2 };
struct shared_state { __u64 word0,word1,version,remaining,reservation_active,submission0,submission1; };
struct continuation { __u64 offset,delta,active; };
struct hold_control { __u64 reached,release,done,timeouts; };
struct observations { __u64 operation,execution_cpu,returned,previous,acquired,released,deferred,writes,remaining_previous,selected_offset,count_release_previous,enrolled,enrollment_previous,active_observed,published,cleanup_previous,cleanup_remaining,ownership_previous,ownership_claimed,publication_attempted,cleanup_ownership_previous,cleanup_claimed,ownership_slot; __s64 map_status; };
#endif
