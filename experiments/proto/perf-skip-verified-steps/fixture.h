// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_WORDS 20480
#define TRACE_EVENTS 1024
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define BUFFER_OFFSET 256
#define PAGE_BYTES 4096
#define DATA_OFFSET 4096
#define RB_OFFSET 8
#define SIZE_OFFSET 24
#define ADDR_OFFSET 40
#define PAGE_OFFSET 48
#define COUNT_OFFSET (BUFFER_OFFSET+24)
#define TABLE_OFFSET (BUFFER_OFFSET+272)
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
