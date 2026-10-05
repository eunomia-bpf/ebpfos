/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COHORT_BINDINGS_H
#define EBPFOS_COHORT_BINDINGS_H
#include <linux/types.h>
#include <linux/ioctl.h>

/* Test owner for compiler-emitted native binding storage, never code addresses. */
struct ebpfos_cohort_binding {
    char function[128];
    __u64 object_id;
    __u64 compiled, fallback;
    __u32 native_btf_id;
    __u32 reserved;
};
#define EBPFOS_COHORT_BIND _IOWR('R', 1, struct ebpfos_cohort_binding)
#define EBPFOS_COHORT_STATS _IOWR('R', 2, struct ebpfos_cohort_binding)
#define EBPFOS_COHORT_CLEAR _IOWR('R', 3, struct ebpfos_cohort_binding)
#endif
