/* SPDX-License-Identifier: GPL-2.0-only */
#include "abi.h"
#include "steps.h"
__u64 native_step(struct shared_state *s,struct continuation *c,struct observations *r,unsigned op,__u64 arg,__u64 transfer) { return step(s,c,r,op,arg,transfer); }
