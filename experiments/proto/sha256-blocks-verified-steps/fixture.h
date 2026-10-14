// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 1024
#define INPUT_WORDS 2048
#define TRACE_EVENTS 10000
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define OUTPUT_OFFSET 128
#define DATA_OFFSET 1024
#define K_OFFSET 4096
#define SCRATCH_OFFSET 6144
#define SCRATCH_BYTES 256
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
