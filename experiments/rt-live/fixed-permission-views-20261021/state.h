// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct fixedperm_window {atomic_uint ready,copied,failed,shared_written,replaced,restored;};
