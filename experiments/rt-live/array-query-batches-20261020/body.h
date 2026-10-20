// SPDX-License-Identifier: GPL-2.0-only
#ifndef RT_BTF_BODY_H
#define RT_BTF_BODY_H
#ifdef RT_BTF_EXECUTE
#include "definition.h"
_Static_assert(sizeof(struct btf)==248,"fixture record extent");
#endif
struct body_sample { unsigned count[2],named[2],start[2],depth,result[4];unsigned long tail[31]; };
#ifdef RT_BTF_EXECUTE
extern unsigned btf_nr_types(const struct btf *);
static inline void evaluate(struct body_sample *s)
{
 struct btf root={0};
 root.nr_types=s->count[0];root.named_start_id=s->named[0];root.start_id=s->start[0];
 struct btf *tail=(struct btf *)s->tail;
 tail->nr_types=s->count[1];tail->named_start_id=s->named[1];tail->start_id=s->start[1];tail->base_btf=0;
 root.base_btf=s->depth==2?tail:0;
 const struct btf *p=(const struct btf *)(s->depth?&root:0);
 s->result[0]=btf_nr_types(p);
 s->result[3]=btf_nr_types(0);
}
#endif
void native_evaluate(struct body_sample *);
#endif
