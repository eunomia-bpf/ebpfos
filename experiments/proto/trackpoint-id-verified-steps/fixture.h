// SPDX-License-Identifier: GPL-2.0-only
#ifndef TRACKPOINT_ID_FIXTURE_H
#define TRACKPOINT_ID_FIXTURE_H
typedef unsigned long long U64;
typedef unsigned int U32;
#define FRAME_WORDS 128
#define INPUT_WORDS 4096
#define TRACE_EVENTS 16384
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define CONSTANT_BASE 8192
#define STRING_BASE 256
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
#endif
