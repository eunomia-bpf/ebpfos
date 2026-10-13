// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define BITMAP_WORDS 1024
#define INPUT_WORDS 2048
#define TRACE_EVENTS 2048
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store { U64 frame[FRAME_WORDS], input[INPUT_WORDS], control[2], trace[TRACE_EVENTS][2]; };
