/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef ENTRY_OBJECT_FIELDS_ABI
#define ENTRY_OBJECT_FIELDS_ABI
#include <linux/types.h>
#include <linux/ioctl.h>
#define ED_CLOSED (1ULL << 63)
#define ED_OLD 0x13579bdfULL
#define ED_NEW 0x2468ace0ULL
#define ED_MUTATED 0x3579bdf1ULL
#define ED_PAIR_MASK 0x55aa55aaULL
enum operation { ED_INIT, ED_CLOSE, ED_REPLACE, ED_REPLACE_MUTATE, ED_OPEN,
                 ED_CALL_AFTER, ED_CALL_SPLIT, ED_CLEANUP };
struct answer {
 __u64 gate, attempts, admitted, calls, helper_calls, local_errors, object_errors;
 __u64 seen_gate, cas_observed, cas_attempts, denied, close_calls, open_calls, open_errors;
 __u64 left, right, selected_id, first, second, new_a, new_b, acquires;
 __u64 removed_id, removed_left_before, removed_right_before, removed_left_after, removed_right_after;
};
struct request { __u64 seed; __u32 operation, pause; };
struct observation { struct answer data; __u64 timeouts; };
#define FIELD_RUN _IOW('F', 1, struct request)
#define FIELD_RESET _IO('F', 2)
#define FIELD_BIND _IO('F', 3)
#define FIELD_ARM _IO('F', 4)
#define FIELD_POLL _IOR('F', 5, __u32)
#define FIELD_RELEASE _IO('F', 6)
#define FIELD_OBSERVE _IOR('F', 7, struct observation)
static inline __u64 helper_value(__u64 seed, unsigned generation) {
 return ((__u64)(generation + 1) << 32) | (seed & 0xffffffffULL);
}
#endif
