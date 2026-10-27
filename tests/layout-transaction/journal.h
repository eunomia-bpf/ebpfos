/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EPOCH_JOURNAL_REQUEST_H
#define EPOCH_JOURNAL_REQUEST_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct epoch_journal_request {
 __u32 btf_fd, sources[2], targets[2];
 __s32 journal_fd;
};
#define EPOCH_JOURNAL_OPEN _IOWR('E', 0, struct epoch_journal_request)
#define EPOCH_JOURNAL_RUN _IOWR('E', 1, struct epoch_journal_request)
#define EPOCH_JOURNAL_FORWARD _IO('E', 2)
#define EPOCH_JOURNAL_READ _IO('E', 3)
struct epoch_journal_policy { __u32 fd, from, to; __s32 result, state; };
#endif
