// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 256
#define INPUT_WORDS 4352
#define TRACE_EVENTS 8192
#define BLOCKS_OFFSET 256
#define PAGES_OFFSET 108
#define PTR_OFFSET 80
#define OFF_OFFSET 128
#define BITS_OFFSET 132
#define ADDRESS_BASE 0x100000000ULL
struct Store { U64 frame[FRAME_WORDS]; U32 input[INPUT_WORDS]; U64 control[4], trace[TRACE_EVENTS][3]; };
