// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct fixed_window {_Atomic unsigned mapped,new_written,returned,old_written,checked,restored;};
_Static_assert(170*sizeof(struct fixed_window)<=8192,"fixed-address stages fit two pages");
