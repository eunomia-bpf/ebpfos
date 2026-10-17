// SPDX-License-Identifier: GPL-2.0-only
#ifndef LINK_DIRECTIONS_ABI
#define LINK_DIRECTIONS_ABI
typedef unsigned long long U64;
struct binding {int fd;unsigned index;U64 patch_ns,grace_ns;};
struct trial {U64 mode,repetitions,seed,elapsed,result;};
#define LINK_BIND 0x7161
#define LINK_RUN 0x7162
#endif
