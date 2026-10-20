// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct locked_window {atomic_uint ready,locked,checked,unlocked,restored;};
