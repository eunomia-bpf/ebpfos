// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
struct binding {int fd;unsigned index;U64 patch_ticks,tsc_khz;};
struct trial {unsigned mode,repetitions;U64 u,s,rtime,previous_u,previous_s;U64 ticks,sum_u,sum_s,last_u,last_s;};
#define COST_BIND 0x7393
#define COST_RUN 0x7394
