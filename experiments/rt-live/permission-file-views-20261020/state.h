// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct permission_window {_Atomic unsigned ready,revoked,copied,checked,dirty,finished;};
_Static_assert(170*sizeof(struct permission_window)<=4096,"permission stages fit one page");
