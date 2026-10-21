// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct threadseal_window {atomic_uint ready,written,parents,restored,done;};
