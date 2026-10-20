// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct fork_window { _Atomic unsigned ready,copied,children,checked,dirty; };
