// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct lockgrow_window {atomic_uint ready,copied,grown,checked,restored;};
