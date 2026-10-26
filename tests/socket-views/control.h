/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SOCKET_CONTROL_H
#define RT_SOCKET_CONTROL_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct rt_socket_observation {
 __s32 descriptor, expected, result, has_mm;
 __u32 calls, errors;
 __u64 method, object;
};
#define RT_SOCKET_OBSERVE _IOWR('S', 0x71, struct rt_socket_observation)
#define RT_SOCKET_KERNEL_CREATE _IOWR('S', 0x72, struct rt_socket_observation)
#define RT_SOCKET_KERNEL_ACCEPT _IOWR('S', 0x73, struct rt_socket_observation)
#endif
