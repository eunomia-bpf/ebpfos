// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct detached_window {_Atomic unsigned ready,copied,executed,children,checked,dirty,finished;};
_Static_assert(170*sizeof(struct detached_window)<=8192,"detached stages fit two pages");
