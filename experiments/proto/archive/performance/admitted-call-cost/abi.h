// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
struct Trial {
 U64 cell[160];
 unsigned char text[256],second[256];
 U64 repetitions,empty,elapsed,result,exhausted,steps,digest;
};
#define COST_RUN 0xc760d747U
