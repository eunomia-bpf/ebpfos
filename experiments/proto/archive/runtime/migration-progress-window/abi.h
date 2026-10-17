/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_PROGRESS_WINDOW_ABI
#define MIGRATION_PROGRESS_WINDOW_ABI
#include <linux/types.h>
enum operation { WRITE=1, CLAIM, READ, PREFIX, SUFFIX, RELEASE };
enum version { ORIGINAL=0, BUSY=1, READY=2 };
enum progress_phase { NOT_STARTED=0, PREFIX_DONE=1, FINISHED=2, COPYING=3 };
enum prefix_flags { HOLD=1, RESERVE=2 };
struct shared_state { __u64 word0, word1, sum, calls, version; };
struct migration_progress { __u64 saved_counter, phase, claimed; };
struct hold_control { __u64 reached, release, done, timeouts; };
struct observations {
 __u64 operation, execution_cpu, returned, version_seen;
 __u64 claim_previous, claim_won, claims, phase_seen;
 __u64 prefix_calls, prefix_applied, prefix_skipped;
 __u64 suffix_calls, suffix_applied, publish_previous;
 __u64 read_value, read_return, reads;
 __u64 write_before, write_return, writes;
};
#endif
