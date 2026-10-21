// SPDX-License-Identifier: GPL-2.0-only
struct request {__u32 pid,mode;int start,end;__u64 address;};
struct response {int result;__u32 count;int seen[4];__u32 calls;__u64 address;};
