// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_WORDS 2048
#define QUERY_OFFSET 4096
#define TRACE_EVENTS 256
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define LITERAL_MAGIC 0x4c49544552414c31ULL
struct Table {U64 offset,rows,maximum_bytes;};
struct LiteralData {U64 magic,count;struct Table tables[3];unsigned char image[INPUT_WORDS*4];};
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
