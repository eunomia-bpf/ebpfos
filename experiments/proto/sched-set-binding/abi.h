// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
struct publication {int fd;unsigned indexes[64];U64 parked,patch_ticks,boundary_ticks,epoch;};
struct sample {unsigned slot,repetitions,direct_native;U64 args[4],ticks,result;};
struct status {U64 epoch,parked,ready,held,calls,bad,mixed,late,tsc_khz;};
#define SET_BIND 0x7281
#define SET_RUN 0x7282
#define SET_START 0x7283
#define SET_STOP 0x7284
#define SET_STATUS 0x7285
#define SET_HOLD 0x7286
#define SET_RELEASE 0x7287
