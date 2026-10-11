/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_ACCESS_HANDOFF_ABI
#define MIGRATION_ACCESS_HANDOFF_ABI
#include <linux/types.h>
enum operation { WRITE=1, CLOSE, READ, COPY, PARENT, CONTINUE };
enum version { ORIGINAL=0, BUSY=1, READY=2, ACTIVE=4 };
struct shared_state { __u64 word0, word1, version; };
struct continuation { __u64 offset, delta, token, completed; };
struct observations { __u64 operation, execution_cpu, returned, previous, acquired, released, deferred, writes; };
#endif
