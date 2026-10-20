// SPDX-License-Identifier: GPL-2.0-only
struct punch_window { _Atomic unsigned ready,copied,punched,checked,dirty; };
_Static_assert(170*sizeof(struct punch_window)<=4096,"punch stages fit one page");
