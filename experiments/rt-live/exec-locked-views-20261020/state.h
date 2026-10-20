// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct lockexec_window {atomic_uint ready,written,checked,restored;uint64_t values[2];};
