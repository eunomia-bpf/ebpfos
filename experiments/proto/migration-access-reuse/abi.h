/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MIGRATION_ACCESS_REUSE_ABI
#define MIGRATION_ACCESS_REUSE_ABI
#include <linux/types.h>
enum operation { WRITE=1,CLOSE,READ,COPY,PARENT,CONTINUE,CANCEL,RELEASE };
enum phase { PENDING=1,RUNNING=2,CANCELLED=3,DONE=4 };
enum flags { HOLD_BEFORE_CLAIM=1 };
struct shared_state { __u64 word0,word1,version; };
struct continuation { __u64 offset,delta,phase,completed; };
struct hold_control { __u64 reached,release,done,timeouts; };
struct observations { __u64 operation,execution_cpu,returned,previous,acquired,released,deferred,writes,running_claimed,cancel_won,count_release_previous,selected_offset,saved_phase,saved_delta; };
#endif
