/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_CANCEL_CHECK_WINDOW_ABI
#define MIGRATION_CANCEL_CHECK_WINDOW_ABI
#include <linux/types.h>
enum operation { WRITE=1, CLAIM, READ, PREFIX, ABORT, RELEASE };
enum version { ORIGINAL=0, BUSY=1 };
enum progress { NOT_STARTED=0, COPYING=3 };
enum prefix_flags { HOLD_BEFORE_CHECK=1, HOLD_AFTER_CHECK=2 };
struct shared_state { __u64 word0, word1, sum, calls, version; };
struct journal_state { __u64 saved_counter, saved_valid, phase, generation; };
struct hold_control { __u64 reached, release, done, timeouts; };
struct observations {
 __u64 operation, execution_cpu, returned, version_seen;
 __u64 claims, claim_previous, claim_won;
 __u64 prefix_calls, prefix_stores, prefix_failures, phase_previous, store_tag_seen, store_phase_seen;
 __u64 owned_generation, check_generation, check_match, prefix_cancelled;
 __u64 abort_calls, undo_valid_seen, undo_value, undo_applied, undo_skipped;
 __u64 release_calls;
 __u64 reads, deferred, read_value, read_return;
 __u64 writes, write_before, write_return;
};
#endif
