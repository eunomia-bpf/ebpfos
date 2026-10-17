// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_WORDS 4096
#define TRACE_EVENTS 256
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define PRIVATE_OFFSET 104
#define POSITION_OFFSET 128
#define ARRAY_OFFSET 256
#define ENTITY_OFFSET 2048
#define ENTITY_BYTES 192
#define FLAGS_OFFSET (ARRAY_OFFSET+264)
#define NEXT_OFFSET 128
#define ALLOW_OFFSET 157
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
