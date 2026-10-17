// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 256
#define INPUT_WORDS 8192
#define TRACE_EVENTS 10000
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define SB_OFFSET 1024
#define NAME_CELL 4096
#define TABLE_OFFSET 4352
#define HANDLER_OFFSET 6144
#define HANDLER_BYTES 64
#define KEY_OFFSET 12288
#define KEY_BYTES 256
#define TEXT_OFFSET 22016
#define BAD_OPS_OFFSET 24576
#define OTHER_OPS_OFFSET 28672
#define INODE_SB_FIELD 24
#define INODE_OP_FIELD 16
#define INODE_FLAGS_FIELD 2
#define SB_XATTR_FIELD 152
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
