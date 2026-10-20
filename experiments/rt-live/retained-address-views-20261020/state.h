// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct retained_window { atomic_uint mapped,duplicated,copied,written,checked,restored; };
