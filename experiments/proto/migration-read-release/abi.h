/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_READ_RELEASE_ABI
#define MIGRATION_READ_RELEASE_ABI
#include <linux/types.h>
enum operation { WRITE=1, CLAIM, READ, COPY, RELEASE, PAIR };
enum version { ORIGINAL=0, BUSY=1, READY=2, ACTIVE=4 };
/* Low two bits describe the layout; each accessor adds four to the word. */
enum access_flags { RELEASE_BEFORE_SECOND=1, HOLD_ACCESS=2 };
struct shared_state { __u64 word0, word1, sum, calls, version; };
struct hold_control { __u64 reached, release, done, timeouts; };
struct observations {
 __u64 operation, execution_cpu, returned, version_seen;
 __u64 claims, claim_previous, claim_won, copies, publish_previous;
 __u64 access_previous, access_won, access_released, write_offset;
 __u64 access_release_previous, selected_version;
 __u64 pairs, pair_counter, pair_marker, pair_return, pair_offset;
 __u64 writes, write_before, write_return, reads, read_value, read_return, deferred, release_calls;
};
#endif
