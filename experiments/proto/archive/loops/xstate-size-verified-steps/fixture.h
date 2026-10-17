// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_WORDS 256
#define TRACE_EVENTS 512
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define OFFSETS_BASE 0
#define SIZES_BASE 128
#define FLAGS_BASE 256
#define ORDER_BASE 384
#define TABLE_WORDS 20
#define CPU_BYTES 336
#define FEATURE_BYTE 77
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
