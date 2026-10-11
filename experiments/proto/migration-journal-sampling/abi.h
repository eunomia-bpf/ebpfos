/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_JOURNAL_SAMPLING_ABI
#define MIGRATION_JOURNAL_SAMPLING_ABI
#include <linux/types.h>
enum operation { WRITE=1, CLAIM, READ, PREFIX, ABORT, RELEASE };
enum abort_flags { OWNERSHIP_FIRST=1, HOLD_BETWEEN_SAMPLES=2 };
enum version { ORIGINAL=0, BUSY=1 };
enum progress { NOT_STARTED=0, PREPARING=2, COPYING=3, WRITING=4, ABORTING=5, STORES_DONE=6 };
#define PHASE_MASK 15ULL
#define ATTEMPT_UNIT 16ULL
struct shared_state { __u64 word0, word1, sum, calls, version; };
struct journal_state { __u64 saved_counter, saved_valid, ownership; };
struct hold_control { __u64 reached, release, done, timeouts; };
struct observations {
 __u64 operation, execution_cpu, returned, version_seen;
 __u64 claim_previous, claim_won, claims;
 __u64 prefix_calls, prefix_stores, prefix_failures, store_claim_previous;
 __u64 abort_calls, abort_rejected, abort_word_previous;
 __u64 undo_valid_seen, undo_value, undo_applied, release_calls;
 __u64 reads, deferred, read_value, read_return;
 __u64 writes, write_before, write_return;
 __u64 owned_word, compared_word, undo_claim_won;
};
#endif
