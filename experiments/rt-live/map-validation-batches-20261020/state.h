// SPDX-License-Identifier: GPL-2.0-only
struct request {__u32 pid,words;__u64 bits[511];};
struct response {int result;__u32 count,seen[4],calls;};
