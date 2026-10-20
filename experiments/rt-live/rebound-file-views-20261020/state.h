// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct rebound_window {_Atomic unsigned published,opened,copied,replaced,reopened,written,checked,closed,finished;};
_Static_assert(170*sizeof(struct rebound_window)<=8192,"replacement stages fit two pages");
