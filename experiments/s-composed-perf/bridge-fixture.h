/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef S_COMPILED_BRIDGE_FIXTURE_H
#define S_COMPILED_BRIDGE_FIXTURE_H
#include <linux/ioctl.h>
#include <linux/types.h>
#define S_BRIDGE_OBJECT 0x5353425249444701ULL
struct s_bridge_sample {
    __u32 kind, calls;
    __u64 compiled, fallback, mismatches, ns, checksum;
};
#define S_BRIDGE_BIND _IOW('S', 40, struct s_bridge_sample)
#define S_BRIDGE_CHECK _IOWR('S', 42, struct s_bridge_sample)
#define S_BRIDGE_TIME _IOWR('S', 43, struct s_bridge_sample)
#define S_BRIDGE_STATS _IOWR('S', 44, struct s_bridge_sample)
#endif
