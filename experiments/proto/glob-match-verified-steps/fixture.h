// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 256
#define PATTERN_BASE 64
#define TEXT_BASE 4096
#define BUFFER_BYTES 2048
#define INPUT_BYTES 8192
#define TRACE_EVENTS 16384
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store { U64 frame[FRAME_WORDS]; unsigned char input[INPUT_BYTES]; U64 control[8],trace[TRACE_EVENTS][3]; };
