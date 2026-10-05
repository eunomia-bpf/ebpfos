/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef I_TYPED_FIXTURE_H
#define I_TYPED_FIXTURE_H
#include <linux/types.h>
#include <linux/ioctl.h>
#define I_TYPED_OBJECT 0x49534c4f5401ULL
struct i_typed_sample {
    __u64 words[12];
    __u64 compiled, fallback;
    __u32 result, oracle;
};
#define I_TYPED_BIND _IO('I', 1)
#define I_TYPED_CLEAR _IO('I', 2)
#define I_TYPED_SAMPLE _IOWR('I', 3, struct i_typed_sample)
#define I_TYPED_STATS _IOR('I', 4, struct i_typed_sample)
#endif
