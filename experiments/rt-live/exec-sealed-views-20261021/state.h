// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct sealexec_window {atomic_uint ready,done,checked;};
