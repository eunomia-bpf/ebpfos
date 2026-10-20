// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct fdclosed_window { atomic_uint ready,written,checked,restored; };
