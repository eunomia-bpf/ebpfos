/* SPDX-License-Identifier: GPL-2.0-only */
#include "abi.h"
#include "hold.h"
extern long record_publish(unsigned,const struct continuation *,__u64);
extern long record_restore(unsigned,const struct continuation *,__u64);
extern void record_claim(unsigned,const struct continuation *);
#include "steps.h"
__u64 native_step(struct shared_state *s,struct continuation *c,struct hold_control *h,struct observations *r,unsigned op,__u64 arg,__u64 flags,unsigned key) {return step(s,c,h,r,op,arg,flags,key);}
