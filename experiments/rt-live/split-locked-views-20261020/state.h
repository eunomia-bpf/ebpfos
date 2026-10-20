// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct locksplit_window {atomic_uint ready,copied,written,checked,restored;};
