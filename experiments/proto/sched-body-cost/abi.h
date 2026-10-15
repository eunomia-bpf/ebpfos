// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long long U64;
struct binding {int fd;unsigned index,id;U64 patch_ns,grace_ns;};
struct trial {U64 mode,repetitions,args[4],elapsed,result;};
struct paired_binding {int fd;unsigned first,second,id;U64 patch_ns,grace_ns;};
#define SCHED_BIND 0x7171
#define SCHED_RUN 0x7172
#define SCHED_PAIR_BIND 0x7173
