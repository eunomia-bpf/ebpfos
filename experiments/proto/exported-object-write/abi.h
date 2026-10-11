/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EXPORTED_OBJECT_WRITE_ABI
#define EXPORTED_OBJECT_WRITE_ABI
#include <linux/types.h>
#include <linux/ioctl.h>
#define EO_CLOSED (1ULL << 63)
#define EO_INITIAL 100ULL
enum operation { EO_INIT, EO_CLOSE, EO_COPY, EO_OPEN, EO_EXPORT, EO_CONSUME, EO_CALL, EO_SAMPLE, EO_CLEANUP };
struct answer {
 __u64 gate, attempts, admitted, entries, calls, helper_calls, object_errors;
 __u64 denied, close_calls, open_calls, open_errors;
 __u64 before, after, selected_id, first, second, new_a, new_b;
 __u64 exports, consumes, source_references;
 __u64 current_id, current_value, export_present, export_id, export_value;
 __u64 copied_value, removed_id, removed_value;
};
struct request { __u64 delta; __u32 operation, reserved; };
#define OBJECT_RUN _IOW('O', 1, struct request)
#define OBJECT_RESET _IO('O', 2)
#define OBJECT_BIND _IO('O', 3)
#define OBJECT_OBSERVE _IOR('O', 4, struct answer)
static inline __u64 helper_value(__u64 value, unsigned generation) {
 return ((__u64)(generation + 1) << 32) | (value & 0xffffffffULL);
}
#endif
