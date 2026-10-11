/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef UNDO_CHECK_REENTRY_ABI
#define UNDO_CHECK_REENTRY_ABI
#include <linux/types.h>
enum operation { CREATE=1, CALL, MIGRATE, DELETE, FULL_INSERT, CHECK, APPLY };
struct shared_state { __u64 counter, marker, sum, calls, identity; };
struct undo_record { __u64 active, identity, key, permit; };
struct observations {
 __u64 operation, execution_cpu;
 __s64 error;
 __u64 writer_before, writer_return, reader_counter, reader_return;
 __u64 writer_calls, reader_calls, migrations, undo_applied, undo_skipped;
 __u64 saved_identity, current_identity, creates, deletes, failed_inserts;
 __u64 checked_identity, check_matches, checks, apply_identity;
};
#endif
