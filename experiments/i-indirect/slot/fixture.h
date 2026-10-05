/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef I_SLOT_FIXTURE_H
#define I_SLOT_FIXTURE_H
#include <linux/types.h>
#include <linux/ioctl.h>
#define I_SLOT_OBJECT 0x49534c4f5401ULL
struct i_slot_sample {
    __u64 words[12];
    __u64 compiled, fallback;
    __u32 result, oracle;
};
#define I_SLOT_BIND _IO('I', 1)
#define I_SLOT_CLEAR _IO('I', 2)
#define I_SLOT_SAMPLE _IOWR('I', 3, struct i_slot_sample)
#define I_SLOT_STATS _IOR('I', 4, struct i_slot_sample)
#endif
