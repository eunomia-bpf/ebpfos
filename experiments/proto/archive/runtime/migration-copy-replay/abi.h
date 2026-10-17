/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_COPY_REPLAY_ABI
#define MIGRATION_COPY_REPLAY_ABI
#include <linux/types.h>
enum operation { WRITE=1, CLAIM, READ, COPY };
enum version { ORIGINAL=0, BUSY=1, READY=2 };
struct shared_state { __u64 word0, word1, sum, calls, version; };
struct observations {
 __u64 operation, execution_cpu, returned, version_seen;
 __u64 claim_previous, claim_won, claims, copies, copy_skipped, publish_previous;
 __u64 read_value, read_return, reads, deferred, write_before, write_return, writes;
};
#endif
