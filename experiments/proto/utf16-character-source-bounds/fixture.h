// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define TABLE_OFFSET 64
#define TABLE_BYTES 224
#define INPUT_OFFSET 512
#define MAX_UNITS 257
#define OUTPUT_OFFSET 2048
#define OUTPUT_BYTES (4*(MAX_UNITS+1))
#define INPUT_BYTES (OUTPUT_OFFSET+OUTPUT_BYTES+64)
#define TRACE_EVENTS 8192
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store {U64 frame[FRAME_WORDS];unsigned char input[INPUT_BYTES];U64 control[3],trace[TRACE_EVENTS][3];};
