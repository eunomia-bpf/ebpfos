// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define LINKED_MAX 64
struct binding {int fd;unsigned count,indexes[LINKED_MAX];U64 epoch,patch_ticks,tsc_khz;};
struct trial {unsigned slot,repetitions,direct,unused;U64 args[5],ticks,result;};
#define LINKED_BIND 0x73a1
#define LINKED_RUN 0x73a2
