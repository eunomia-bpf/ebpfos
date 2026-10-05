/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef S_SLOT_BENCH_H
#define S_SLOT_BENCH_H
#include <linux/ioctl.h>
#include <linux/types.h>
#define S_SLOT_OBJECT 0x53534c4f54000001ULL
#define S_SLOT_ROLE 1ULL
struct s_slot_sample {
    __u32 mode, calls;
    __u64 seed, ns, checksum;
    __s32 error;
    __u32 result;
};
#define S_SLOT_SAMPLE _IOWR('S', 10, struct s_slot_sample)
#define S_SLOT_QUIESCE _IOW('S', 11, __u64)
#define S_SLOT_RESUME _IO('S', 12)
/* Hold a complete direct call, inside its verified body. */
#define S_SLOT_HOLD _IOWR('S', 13, struct s_slot_sample)
#define S_SLOT_HOLD_STATE _IOR('S', 14, __u32)
/* Isolated stage diagnostics; not alternate production entry paths. */
#define S_SLOT_STAGE _IOWR('S', 15, struct s_slot_sample)
struct s_slot_scope_info {
    __u64 object;
    __u32 needs_steps;
};
#define S_SLOT_SCOPE_INFO _IOWR('S', 16, struct s_slot_scope_info)
#define S_SLOT_STAGE_GATE 0U
#define S_SLOT_STAGE_CALLBACKS 1U
#define S_SLOT_STAGE_ACCOUNTING 2U
#define S_SLOT_STAGE_STEPS 3U
#define S_SLOT_STAGE_JIT 4U
#define S_SLOT_STAGE_CALLBACKS_DIRECT 5U
#endif
