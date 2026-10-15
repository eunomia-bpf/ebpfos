// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
struct binding {int fd;unsigned index,id,offset,category;U64 patch_ticks,tsc_khz;};
struct trial {unsigned mode,repetitions;U64 elapsed,result,input_before,input_after;};
#define TASK_BIND 0x7391
#define TASK_RUN 0x7392
