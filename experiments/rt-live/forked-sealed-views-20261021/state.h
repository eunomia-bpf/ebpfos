// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct sealchild_window {atomic_uint ready,child_ready,done,checked,restored;};
