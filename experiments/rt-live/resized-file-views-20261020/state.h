// SPDX-License-Identifier: GPL-2.0-only
struct resize_window { _Atomic unsigned ready,shrunk,checked,grown,dirty; };
_Static_assert(170*sizeof(struct resize_window)<=4096,"resize stages fit one page");
