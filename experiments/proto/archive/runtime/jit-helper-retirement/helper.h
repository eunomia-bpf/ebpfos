/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline unsigned replacement_body(__u64 seed){
 volatile __u64 words[16];unsigned i,errors=0;
 BODY_UNROLL
 for(i=0;i<16;i++)words[i]=seed+i+0x100;
 rebind_pause();
 BODY_UNROLL
 for(i=0;i<16;i++)errors+=words[i]!=seed+i+0x100;
 struct rebind_answer *a=body_answer();
 a->helper_result=step_value(seed,1);a->helper_calls++;a->helper_errors+=errors;
 return 0;
}
