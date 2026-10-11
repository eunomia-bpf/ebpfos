/* SPDX-License-Identifier: GPL-2.0-only */
#include "abi.h"
#include "hold.h"
#include "steps.h"
__u64 native_step(struct shared_state *s,struct continuation *c,struct continuation *other,struct hold_control *h,struct observations *r,unsigned op,__u64 arg,__u64 flags) {return step(s,c,other,h,r,op,arg,flags);}
