// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct orphan_window {_Atomic unsigned ready,copied,parents,executed,children,checked,dirty,finished;};
_Static_assert(170*sizeof(struct orphan_window)<=8192,"orphan stages fit two pages");
