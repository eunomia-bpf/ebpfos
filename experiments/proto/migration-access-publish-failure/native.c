/* SPDX-License-Identifier: GPL-2.0-only */
#include "abi.h"
extern long record_publish(unsigned,const struct continuation *);
#include "steps.h"
__u64 native_step(struct shared_state *s,struct continuation *c,struct observations *r,unsigned op,unsigned key,__u64 arg,__u64 flags) {return step(s,c,r,op,key,arg,flags);}
