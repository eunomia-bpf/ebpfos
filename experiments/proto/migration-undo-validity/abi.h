/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_UNDO_VALIDITY_ABI
#define MIGRATION_UNDO_VALIDITY_ABI
#include <linux/types.h>
enum operation { WRITE=1, CLAIM, READ, PREFIX, ABORT };
enum version { ORIGINAL=0, BUSY=1 };
enum progress { NOT_STARTED=0, COPYING=3 };
enum failpoint { BEFORE_SAVE=1, AFTER_SAVE, AFTER_STORE };
struct shared_state { __u64 word0, word1, sum, calls, version; };
struct journal_state { __u64 saved_counter, saved_valid, phase; };
struct observations {
 __u64 operation, execution_cpu, returned, version_seen;
 __u64 claims, claim_previous, claim_won;
 __u64 prefix_calls, prefix_failures, failpoint, phase_previous;
 __u64 abort_calls, undo_applied, undo_skipped, undo_valid_seen, undo_value;
 __u64 reads, deferred, read_value, read_return;
 __u64 writes, write_before, write_return;
};
#endif
