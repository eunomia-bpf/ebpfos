/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline unsigned step_effect(__u64 seed,unsigned slot,unsigned generation){
 struct publication_answer *a=body_answer();
 if(slot){a->second=step_value(seed,generation);a->new_b+=generation;}
 else{a->first=step_value(seed,generation);a->new_a+=generation;}
 a->helper_calls++;return 0;
}
