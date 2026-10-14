// SPDX-License-Identifier: GPL-2.0-only
#ifndef CALL_LENGTH_FIXTURE_H
#define CALL_LENGTH_FIXTURE_H
typedef unsigned long long U64;
typedef unsigned int U32;
#define FRAME_WORDS 128
#define INPUT_WORDS 2048
#define TRACE_EVENTS 8192
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define CLASS_BASE 256
#define POINT_BASE 512
#define SYSTEM_BASE 1024
#define EVENT_BASE 4096
#define CALL_CLASS_OFFSET 16
#define CALL_NAME_OFFSET 24
#define CALL_FLAGS_OFFSET 88
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
#endif
