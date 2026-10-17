// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 512
#define INPUT_WORDS 4352
#define TRACE_EVENTS 4096
#define ENTITY_OFFSET 1024
#define ENTITY_BYTES 256
#define MAX_NODES 63
#define RB_OFFSET 16
#define ROOT_OFFSET 64
#define CACHE_OFFSET 72
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
static inline unsigned fixture_kind(U64 off,unsigned supplied) {
 if(off>=ENTITY_OFFSET && off<ENTITY_OFFSET+ENTITY_BYTES*MAX_NODES && (off-ENTITY_OFFSET)%ENTITY_BYTES==RB_OFFSET)return 2;
 return supplied;
}
