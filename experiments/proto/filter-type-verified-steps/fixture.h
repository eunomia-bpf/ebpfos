// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 2048
#define INPUT_WORDS 4096
#define TRACE_EVENTS 20000
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define CONSTANT_OFFSET 512
#define CONSTANT_STRIDE 64
#define MAX_CONSTANTS 16
#define TYPE_OFFSET 4096
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
