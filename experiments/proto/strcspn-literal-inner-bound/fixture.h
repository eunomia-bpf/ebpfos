// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define INPUT_BYTES 2048
#define REJECT_BYTES 16
#define TRACE_EVENTS 4096
#define FRAME_WORDS 128
#define ADDRESS_BASE 0x100000000ULL
#define REJECT_BASE (ADDRESS_BASE+4096)
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define LITERAL_MAGIC 0x5354524353504e31ULL
struct Literal {U64 size;unsigned char bytes[REJECT_BYTES];};
struct LiteralData {U64 magic,count;struct Literal literals[2];};
struct Store {U64 frame[FRAME_WORDS];unsigned char input[INPUT_BYTES],reject[REJECT_BYTES];U64 control[4],trace[TRACE_EVENTS];};
