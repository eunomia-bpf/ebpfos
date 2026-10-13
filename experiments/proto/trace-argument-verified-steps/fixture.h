// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 512
#define INPUT_WORDS 8192
#define TRACE_EVENTS 32768
#define A_OFFSET 64
#define B_OFFSET 8192
#define COUNT_OFFSET 32
#define ARGS_OFFSET 48
#define ARG_BYTES 56
#define ELEMENT_COUNT_OFFSET 16
#define NAME_OFFSET 24
#define TYPE_OFFSET 48
#define A_TEXT 16384
#define B_TEXT 20480
#define BAD_TEXT 24576
#define TYPE_OBJECTS 28672
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
struct Store { U64 frame[FRAME_WORDS]; U32 input[INPUT_WORDS]; U64 control[4], trace[TRACE_EVENTS][3]; };
