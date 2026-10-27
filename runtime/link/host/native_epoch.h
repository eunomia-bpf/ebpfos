/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_NATIVE_EPOCH_H
#define RT_NATIVE_EPOCH_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct native_epoch_request { __u32 from,to; __s32 fd; };
#define NATIVE_EPOCH_OPEN _IOR('N',0,struct native_epoch_request)
#define NATIVE_EPOCH_STEP _IOW('N',1,struct native_epoch_request)
#define NATIVE_EPOCH_TEST _IO('N',2)
#define NATIVE_EPOCH_READERS _IO('N',3)
#define NATIVE_EPOCH_READERS_STOP _IO('N',4)
#endif
