// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct interval_window {_Atomic unsigned mapped,written,reopened,refilled,checked,restored;};
_Static_assert(170*sizeof(struct interval_window)<=4096,"interval stages fit one page");
