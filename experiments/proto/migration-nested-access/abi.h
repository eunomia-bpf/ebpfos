/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_NESTED_ACCESS_ABI
#define MIGRATION_NESTED_ACCESS_ABI
#include <linux/types.h>
enum operation { WRITE=1, CLOSE, READ, COPY, RELEASE, OUTER };
enum version { ORIGINAL=0, BUSY=1, READY=2, ACTIVE=4 };
enum access_flags { BORROW_OUTER_ACCESS=1, HOLD_ACCESS=2 };
struct shared_state { __u64 word0, word1, sum, calls, version; };
struct hold_control { __u64 reached, release, done, timeouts; };
struct observations {
 __u64 operation, execution_cpu, returned, version_seen;
 __u64 claims, claim_previous, claim_won, copies, publish_previous;
 __u64 access_previous, access_won, access_released, write_offset;
 __u64 access_release_previous, selected_version;
 __u64 nested_calls, nested_seen, nested_before, nested_return, nested_reserved;
 __u64 nested_released, nested_release_previous, nested_borrowed, nested_rejected;
 __u64 outer_first_before, outer_first_return;
 __u64 writes, write_before, write_return, reads, read_value, read_return, deferred, release_calls;
};
#endif
