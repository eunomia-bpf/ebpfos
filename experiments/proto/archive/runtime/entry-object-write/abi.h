/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef ENTRY_OBJECT_WRITE_ABI
#define ENTRY_OBJECT_WRITE_ABI
#include <linux/types.h>
#include <linux/ioctl.h>
#define ED_CLOSED (1ULL << 63)
#define ED_INITIAL 100ULL
enum operation { ED_INIT, ED_CLOSE, ED_COPY, ED_OPEN, ED_CALL, ED_SAMPLE, ED_CLEANUP };
struct answer {
 __u64 gate, attempts, admitted, calls, helper_calls, local_errors, object_errors;
 __u64 seen_gate, cas_observed, cas_attempts, denied, close_calls, open_calls, open_errors;
 __u64 before, after, selected_id, first, second, new_a, new_b, acquires;
 __u64 current_id, current_value, copied_value, removed_id, removed_value;
};
struct request { __u64 delta; __u32 operation, pause; };
struct observation { struct answer data; __u64 timeouts; };
#define WRITE_RUN _IOW('W', 1, struct request)
#define WRITE_RESET _IO('W', 2)
#define WRITE_BIND _IO('W', 3)
#define WRITE_ARM _IO('W', 4)
#define WRITE_POLL _IOR('W', 5, __u32)
#define WRITE_RELEASE _IO('W', 6)
#define WRITE_OBSERVE _IOR('W', 7, struct observation)
static inline __u64 helper_value(__u64 value, unsigned generation) {
 return ((__u64)(generation + 1) << 32) | (value & 0xffffffffULL);
}
#endif
