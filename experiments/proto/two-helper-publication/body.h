/* SPDX-License-Identifier: GPL-2.0-only */
static BODY_NOINLINE unsigned publication_body(__u64 seed){
 volatile __u64 words[4];unsigned i,errors=0;
 BODY_UNROLL
 for(i=0;i<4;i++)words[i]=seed+i;
 call_a(seed);call_b(seed+1);
 BODY_UNROLL
 for(i=0;i<4;i++)errors+=words[i]!=seed+i;
 struct publication_answer *a=body_answer();a->local_errors+=errors;a->calls++;
 return errors;
}
