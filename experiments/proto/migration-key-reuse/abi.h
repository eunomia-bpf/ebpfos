/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_KEY_REUSE_ABI
#define MIGRATION_KEY_REUSE_ABI
#include <linux/types.h>
enum operation { CREATE=1, CALL, MIGRATE, DELETE, UNDO, FULL_INSERT };
struct shared_state { __u64 counter, marker, sum, calls, identity; };
struct undo_record { __u64 active, identity, key; };
struct observations {
 __u64 operation, execution_cpu;
 __s64 error;
 __u64 writer_before, writer_return, reader_counter, reader_return;
 __u64 writer_calls, reader_calls, migrations, undo_applied, undo_skipped;
 __u64 saved_identity, current_identity, creates, deletes, failed_inserts;
};
#endif
