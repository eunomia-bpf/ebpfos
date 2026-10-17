// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define PACKET_OFFSET 64
#define FIRST_OFFSET (PACKET_OFFSET+16)
#define MAX_RECORDS 257
#define MAX_PAGES 8
#define INPUT_BYTES (FIRST_OFFSET+MAX_RECORDS*(16+8*MAX_PAGES))
#define DEVICE_ROOM INPUT_BYTES
#define TRACE_EVENTS 2048
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store {U64 frame[FRAME_WORDS];unsigned char input[INPUT_BYTES];U64 control[2],trace[TRACE_EVENTS][3];};
