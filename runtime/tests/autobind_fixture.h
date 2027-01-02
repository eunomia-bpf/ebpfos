/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef EBPFOS_AUTOBIND_FIXTURE_H
#define EBPFOS_AUTOBIND_FIXTURE_H
#include <linux/types.h>
#include <linux/ioctl.h>
enum l9_method { L9_FILE, L9_INODE, L9_PAGES, L9_PROTO, L9_SCHED, L9_SOCKET, L9_WORK, L9_TIMER, L9_METHODS };
struct l9_status {
 __u64 seen[L9_METHODS];
 __u64 file, inode, sock, class_address, file_table, inode_table, page_table, proto_table, socket_table;
 __s32 file_fd, socket_fd;
 __u32 container;
 __u64 file_seek_method;
 __u64 file_seek_native_text_shared;
 __u64 socket_send_method, class_yield_method;
 __u64 socket_native_text_shared, class_native_text_shared;
};
struct l9_async { __u32 container; __s32 work_result, timer_result; };
#define L9_STATUS _IOWR('9', 1, struct l9_status)
#define L9_QUEUE _IOW('9', 2, struct l9_async)
#define L9_RELEASE _IO('9', 3)
#define L9_WAIT _IOWR('9', 4, struct l9_async)
#define L9_SOCKET_METHOD _IOW('9', 5, struct l9_status)
#define L9_WORK_ON_CPU _IO('9', 6)
#endif
