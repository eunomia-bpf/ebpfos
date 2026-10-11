/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_ACCESS_OBJECT_ABI
#define MIGRATION_ACCESS_OBJECT_ABI
#include <linux/types.h>
enum operation { WRITE=1, CLOSE, READ, COPY, RELEASE, OUTER };
enum version { ORIGINAL=0, BUSY=1, READY=2, ACTIVE=4 };
enum access_flags { RESERVE_TARGET=1, HOLD_ACCESS=2 };
struct shared_state { __u64 word0, word1, sum, calls, version; };
struct hold_control { __u64 reached, release, done, timeouts; };
struct observations {
 __u64 operation,execution_cpu,returned,version_seen,claims;
 __u64 claim_previous,claim_won,copies,publish_previous,access_previous;
 __u64 access_won,access_released,write_offset,access_release_previous,selected_version;
 __u64 target_previous,target_reserved,target_release_previous,target_released,target_selected_version;
 __u64 target_offset,outer_first_before,outer_first_return,nested_calls,nested_before;
 __u64 nested_return,writes,write_before,write_return,reads;
 __u64 read_value,read_return,deferred,release_calls;
 };
#endif
