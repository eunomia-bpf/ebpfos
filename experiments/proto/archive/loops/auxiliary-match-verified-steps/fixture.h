// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 512
#define INPUT_WORDS 4096
#define TRACE_EVENTS 8192
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define DEVICE_OFFSET 0
#define INIT_NAME_FIELD 80
#define TABLE_OFFSET 512
#define ID_BYTES 48
#define ID_NAME_BYTES 40
#define NAME_OFFSET 8192
#define OTHER_NAME_OFFSET 10240
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
