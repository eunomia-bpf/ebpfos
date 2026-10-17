// SPDX-License-Identifier: GPL-2.0-only
#ifndef SEEK_DATA_FIXTURE_H
#define SEEK_DATA_FIXTURE_H
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_WORDS 8192
#define TRACE_EVENTS 512
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define USER_SENTINEL 0x55aaaa55dead1234ULL
#define FILE_PRIVATE_OFFSET 24
#define USER_BASE 512
#define CLEAR_BASE 16384
#define ACTOR_FLAG 1024
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[8],trace[TRACE_EVENTS][3];};
static inline U64 sample_value(unsigned stage,unsigned slot,unsigned profile){if(profile==1)return ~0ULL-((U64)stage)*17-((U64)slot)*11;if(profile==2)return ((U64)stage)*2+slot;return 0x0123456789abcdefULL^(((U64)stage)<<20)^(((U64)slot)<<56);}
#endif
