// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define MAX_ROWS 257
#define TABLE_OFFSET 4096
#define PORT_OFFSET 64
#define PORT_ID_OFFSET 201
#define INPUT_WORDS (8192/4)
#define TRACE_EVENTS 8192
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
