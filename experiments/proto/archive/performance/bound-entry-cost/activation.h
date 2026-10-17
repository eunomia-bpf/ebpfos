// SPDX-License-Identifier: GPL-2.0-only
#ifndef PX2_BOUND_ENTRY_ABI
#define PX2_BOUND_ENTRY_ABI
typedef unsigned long long U64;
struct entry_trial { U64 mode,repetitions,seed,elapsed,result; };
struct entry_binding { int fd;unsigned pad;U64 patch_ns,grace_ns; };
struct entry_status { U64 ready,released,expired,old_calls,new_calls,bad,patched,drained; };
#define ENTRY_BIND 0x7061
#define ENTRY_RUN 0x7062
#define ENTRY_START 0x7063
#define ENTRY_STOP 0x7064
#define ENTRY_STATUS 0x7065
#define ENTRY_RELEASE 0x7066
#define ENTRY_HOLD 0x7067
#define ENTRY_RESET 0x7068
#endif
