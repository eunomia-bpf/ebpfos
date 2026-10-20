// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct remap_window { atomic_uint mapped,moved,written,checked,restored; };
