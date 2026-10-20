// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct transfer_window {_Atomic unsigned published,ready,revoked,copied,written,checked,closed,finished;};
_Static_assert(170*sizeof(struct transfer_window)<=8192,"transfer stages fit two pages");
