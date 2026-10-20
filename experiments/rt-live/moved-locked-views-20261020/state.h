// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct lockmove_window {atomic_uint ready,moved,checked,restored;};
