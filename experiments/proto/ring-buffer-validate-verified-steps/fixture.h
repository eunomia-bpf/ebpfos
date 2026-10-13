// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 256
#define INPUT_WORDS 2304
#define TRACE_EVENTS 1024
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define PAGE_OFFSET 256
#define COMMIT_OFFSET (PAGE_OFFSET+8)
#define DATA_OFFSET (PAGE_OFFSET+16)
#define DATA_BYTES 8192
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
