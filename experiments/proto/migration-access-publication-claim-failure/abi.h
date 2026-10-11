/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_ACCESS_PUBLICATION_CLAIM_FAILURE_ABI
#define MIGRATION_ACCESS_PUBLICATION_CLAIM_FAILURE_ABI
#include <linux/types.h>
enum operation { PARENT=1,CONTINUE,CLOSE,COPY,READ,ENROLL,RELEASE,CANCEL };
enum flags { CLAIM_PUBLICATION=1,HOLD_PUBLICATION=2,CLAIM_BEFORE_HOLD=4,CLEANUP_OLD_STATE=8 };
struct shared_state { __u64 word0,word1,version,remaining,reservation_active,submission_active; };
struct continuation { __u64 offset,delta,active; };
struct hold_control { __u64 reached,release,done,timeouts; };
struct observations { __u64 operation,execution_cpu,returned,previous,acquired,released,deferred,writes,remaining_previous,selected_offset,count_release_previous,enrolled,enrollment_previous,active_observed,published,cleanup_previous,cleanup_remaining,ownership_previous,ownership_claimed,publication_attempted,cleanup_ownership_previous,cleanup_claimed; __s64 map_status; };
#endif
