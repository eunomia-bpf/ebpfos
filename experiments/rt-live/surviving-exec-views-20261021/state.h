// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct surviving_window {atomic_uint ready,before,prechecked,opened,after,read,done;uint64_t values[2];};
_Static_assert(170*sizeof(struct surviving_window)<=8192,"surviving-worker state fits its file");
