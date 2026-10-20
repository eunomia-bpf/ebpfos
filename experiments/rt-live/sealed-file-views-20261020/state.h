// SPDX-License-Identifier: GPL-2.0-only
#ifndef RT_SEALED_FILE_STATE_H
#define RT_SEALED_FILE_STATE_H
#include <stdatomic.h>
#define SEAL_WINDOWS 170
struct seal_window { _Atomic unsigned ready,future,dirty,unmapped,complete; };
_Static_assert(SEAL_WINDOWS*sizeof(struct seal_window)<=4096,"seal stages fit one page");
#define FINAL_SEALS (F_SEAL_FUTURE_WRITE|F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL)
#endif
