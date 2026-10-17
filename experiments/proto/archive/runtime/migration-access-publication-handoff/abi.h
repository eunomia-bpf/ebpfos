/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_ACCESS_PUBLICATION_HANDOFF_ABI
#define MIGRATION_ACCESS_PUBLICATION_HANDOFF_ABI
#include <linux/types.h>
enum operation { PARENT=1,CONTINUE,CLOSE,COPY,READ,ENROLL,RELEASE };
enum flags { READY_NEW=1,HOLD_PUBLICATION=2 };
struct shared_state { __u64 word0,word1,version,remaining,reservation_active; };
struct continuation { __u64 offset,delta,active; };
struct hold_control { __u64 reached,release,done,timeouts; };
struct observations { __u64 operation,execution_cpu,entry_slot,returned,previous,acquired,released,deferred,writes,remaining_previous,selected_offset,observed_delta,count_release_previous,enrolled,enrollment_previous,active_observed,published,publication_attempted,cleanup_previous,cleanup_remaining,publication_slot,payload_claim_previous,payload_claimed,restore_refused,restoration_attempted,payload_release_previous,payload_released; __s64 restoration_status,map_status; };
#endif
