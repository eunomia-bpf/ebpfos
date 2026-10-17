// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define STATE_MAX 10
struct binding { int fd; unsigned count,indexes[STATE_MAX]; U64 epoch,patch_ticks,tsc_khz; };
struct trial { unsigned slot,input,direct,repetitions; U64 ticks,result,state[8]; unsigned byte_match,unused; };
#define STATE_BIND 0x73b1
#define STATE_RUN 0x73b2
