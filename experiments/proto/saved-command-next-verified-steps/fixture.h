// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define GLOBAL_OFFSET 8
#define POS_OFFSET 24
#define SEQ_OFFSET 64
#define SAVED_OFFSET 256
#define SAVED_BYTES 131096
#define TABLE_OFFSET (SAVED_OFFSET+SAVED_BYTES)
#define MAX_SLOTS 1025
#define INPUT_BYTES (TABLE_OFFSET+4*(MAX_SLOTS+2))
#define TRACE_EVENTS 2048
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store {U64 frame[FRAME_WORDS];unsigned char input[INPUT_BYTES];U64 control[2],trace[TRACE_EVENTS][3];};
