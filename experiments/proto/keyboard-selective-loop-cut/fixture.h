// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 256
#define INPUT_WORDS 1024
#define TRACE_EVENTS 2048
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define SHIFT_OFFSET 64
#define COUNTER_OFFSET 128
#define BITMAP_OFFSET 256
#define BITMAP_BYTES 96
#define MAPS_OFFSET 512
#define MAPS_BYTES 2048
#define KEYS_OFFSET 3072
#define KEY_BYTES 512
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
