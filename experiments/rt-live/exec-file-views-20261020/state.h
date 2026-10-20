// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct exec_window { _Atomic unsigned ready,copied,executed,children,checked,dirty; };
