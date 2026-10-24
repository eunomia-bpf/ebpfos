/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_OBJECT_TEST_COMMANDS_H
#define RT_OBJECT_TEST_COMMANDS_H
#include <linux/ioctl.h>
#define RT_OBJECT_WORK _IO('R', 0)
#define RT_OBJECT_FRESH _IO('R', 1)
#define RT_OBJECT_HOLD _IO('R', 2)
#define RT_OBJECT_ENTERED _IO('R', 3)
#define RT_OBJECT_RELEASE _IO('R', 4)
#define RT_OBJECT_FAULT _IO('R', 5)
#define RT_OBJECT_CLEAR_TASK _IO('R', 6)
#endif
