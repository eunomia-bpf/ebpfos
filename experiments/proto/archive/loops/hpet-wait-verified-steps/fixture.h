// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_WORDS 128
#define TRACE_EVENTS 512
#define HPET_OFFSET 128
#define LOCAL_TAG 0xffff0000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ACTOR_FLAG 1024
#define ADDRESS_BASE 0x100000000ULL
struct Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[4],trace[TRACE_EVENTS][3];};
static inline U64 poll_word(U64 old,unsigned failures,unsigned mode,U64 lock,U64 stage){U64 value=old;if(stage>=failures){if(mode)value=(U32)old^0x80000001u;if(mode!=1)lock=0;}return (value<<32)|lock;}
static inline U64 after_word(U64 old,U64 lock,U64 sample){return (sample>>32)==old && (U32)sample ? ((old^0x80000001ULL)<<32) : (old<<32)|lock;}
