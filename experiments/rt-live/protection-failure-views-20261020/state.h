// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct protection_window { atomic_uint mapped,attempted,written,checked,restored; };
