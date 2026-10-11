/* SPDX-License-Identifier: GPL-2.0-only */
static BODY_NOINLINE unsigned rebind_body(__u64 seed){
 volatile __u64 words[16];unsigned i,errors=0;
 struct rebind_answer *a=body_answer();
 BODY_UNROLL
 for(i=0;i<16;i++)words[i]=seed+i;
 call_step(seed);a->first=a->helper_result;
 rebind_pause();
 /* Distinct arguments keep these two source calls distinct under optimization. */
 call_step(seed+1);a->second=a->helper_result;
 BODY_UNROLL
 for(i=0;i<16;i++)errors+=words[i]!=seed+i;
 a->local_errors+=errors;a->calls++;return errors;
}
