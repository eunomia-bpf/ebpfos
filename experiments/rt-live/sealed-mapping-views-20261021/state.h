// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct sealmap_window {atomic_uint ready,sealed,written,checked,restored;};
