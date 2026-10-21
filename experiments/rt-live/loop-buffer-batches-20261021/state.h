// SPDX-License-Identifier: GPL-2.0-only
struct request {__u32 pid,mode,variant;__u64 start,end,flags;char buffer[64];};
struct response {int create_result,clone_result,adjust_result,read_result,write_result,parser_result;__u32 calls,first,source_after;__u64 source_size,clone_size,parser_value;};
