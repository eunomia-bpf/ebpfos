// SPDX-License-Identifier: GPL-2.0-only
struct request {__u32 pid,variant;char buffer[32];};
struct response {int result;__u32 calls,is_rdonly;__u64 size;};
