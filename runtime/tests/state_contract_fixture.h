/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef F7_STATE_FIXTURE_H
#define F7_STATE_FIXTURE_H
#include <linux/ioctl.h>
#include <linux/types.h>
struct f7_probe { __s32 fd, mode; __u64 inode, sock; __u32 value, selected;
 __u32 source_type, active_good; __u64 cgroup, table; };
#define F7_INIT _IOW('7', 1, struct f7_probe)
#define F7_STEP _IOWR('7', 2, struct f7_probe)
#define F7_PROBE _IOWR('7', 3, struct f7_probe)
#define F7_BIND _IO('7', 4)
#define F7_UNBIND _IO('7', 5)
#endif
