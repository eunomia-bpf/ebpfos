// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct lastthread_window {atomic_uint ready,written,parents,checked,restored,done;};
