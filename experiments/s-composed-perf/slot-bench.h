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
struct s_slot_model {
    char name[128];
    __s32 error;
    __u32 func_id;
    __u8 nr_args, ret_size, arg_size[12], arg_flags[12];
    __s32 btf_fd;
};
#define S_SLOT_MODEL _IOWR('S', 17, struct s_slot_model)
#define S_SLOT_NATIVE_PREPARE _IO('S', 18)
#define S_SLOT_NATIVE_CHECK _IO('S', 19)
#define S_SLOT_POINTER_PREPARE _IO('S', 20)
#define S_SLOT_POINTER_CHECK _IO('S', 21)
#define S_SLOT_MODEL_FROM_BTF _IOWR('S', 22, struct s_slot_model)
#define S_SLOT_POINTER_RETURN_PREPARE _IO('S', 23)
#define S_SLOT_POINTER_RETURN_CHECK _IO('S', 24)
#define S_SLOT_POINTER_RETURN_STALE_CHECK _IO('S', 25)
#define S_SLOT_LEASE_AGGREGATE_CHECK _IO('S', 26)
#define S_SLOT_LEASE_POINTER_CHECK _IO('S', 27)
#define S_SLOT_LEASE_POINTER_RETURN_CHECK _IO('S', 28)
#define S_SLOT_OWNED_POINTER_CHECK _IOWR('S', 29, struct s_slot_sample)
#define S_SLOT_ENTRY_REJECTION _IOWR('S', 30, struct s_slot_sample)
#define S_SLOT_CONTEXT_OBJECT (S_SLOT_OBJECT + 6)
#define S_SLOT_NULLABLE_CHECK _IOWR('S', 31, struct s_slot_sample)
#define S_SLOT_LEASE_ZERO_CHECK _IO('S', 32)
/* A held call ends only after the test observes drain/publication. */
#define S_SLOT_HOLD_ARM _IO('S', 33)
#define S_SLOT_HOLD_RELEASE _IO('S', 34)
struct s_slot_hold_gate {
    __u64 object;
    __u32 closed;
};
#define S_SLOT_HOLD_GATE _IOWR('S', 35, struct s_slot_hold_gate)
#define S_SLOT_ACCOUNTING_LIMITS _IO('S', 36)
/* End-to-end selection through a real published multi-role bundle. */
struct s_slot_roles {
    __u64 object, role, ns, checksum;
    __u32 calls, native;
    __s32 error;
};
#define S_SLOT_ROLES _IOWR('S', 37, struct s_slot_roles)
#endif
