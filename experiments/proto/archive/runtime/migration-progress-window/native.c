/* SPDX-License-Identifier: GPL-2.0-only */
#include "abi.h"
#include "hold.h"
#include "steps.h"
__u64 native_step(struct shared_state *s, struct migration_progress *j, struct hold_control *h, struct observations *r, unsigned op, __u64 arg) {
 return step(s,j,h,r,op,arg);
}
