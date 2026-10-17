/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_ACCESS_CLAIM_RESERVATION_FAILURE_ABI
#define MIGRATION_ACCESS_CLAIM_RESERVATION_FAILURE_ABI
#include <linux/types.h>
enum operation { PARENT=1,CONTINUE,CLOSE,COPY,READ,ENROLL,RELEASE };
enum flags { HOLD_FAILURE=1,FAIL_BINDING=2,RESTORE_PAYLOAD=4,CLAIM_BEFORE=8,CLAIM_AFTER=16,HOLD_RESERVATION=32,RELEASE_PAYLOAD=64,PUBLISH_SPARE=128 };
struct shared_state { __u64 word0,word1,version,remaining,reservation_active; };
struct continuation { __u64 offset,delta,active; };
struct hold_control { __u64 reached,release,done,timeouts; };
struct observations { __u64 operation,execution_cpu,entry_slot,returned,previous,acquired,released,deferred,writes,remaining_previous,selected_offset,observed_delta,count_release_previous,enrolled,enrollment_previous,active_observed,published,publication_attempted,cleanup_previous,cleanup_remaining,publication_slot,payload_claim_previous,payload_claimed,restore_refused,restoration_attempted,payload_release_previous,payload_released; __s64 restoration_status,map_status; };
#endif
