// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct clone_window {atomic_uint ready,cloned,written,checked,restored;};
