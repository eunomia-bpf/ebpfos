// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 512
#define INPUT_WORDS 16384
#define TRACE_EVENTS 8192
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define DESC_OFFSET 1024
#define BATTERY_OFFSET 2048
#define BATTERY_FIELD 648
#define LIST_FIELD 688
#define NODE_OFFSET 4096
#define NODE_BYTES 40
#define EXT_OFFSET 8192
#define EXT_BYTES 64
#define MAIN_ARRAY 16384
#define EXT_ARRAY 24576
#define ARRAY_BYTES 512
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
