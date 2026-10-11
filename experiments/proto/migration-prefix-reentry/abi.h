/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_PREFIX_REENTRY_ABI
#define MIGRATION_PREFIX_REENTRY_ABI
#include <linux/types.h>
enum operation { WRITE=1, CLAIM, READ, PREFIX, SUFFIX };
enum version { ORIGINAL=0, BUSY=1, READY=2 };
struct shared_state { __u64 word0, word1, sum, calls, version; };
struct migration_progress { __u64 saved_counter, phase; };
struct observations {
 __u64 operation, execution_cpu, returned, version_seen;
 __u64 claim_previous, claim_won, claims;
 __u64 prefix_calls, prefix_applied, prefix_skipped;
 __u64 suffix_calls, suffix_applied, publish_previous;
 __u64 read_value, read_return, reads, deferred;
 __u64 write_before, write_return, writes;
};
#endif
