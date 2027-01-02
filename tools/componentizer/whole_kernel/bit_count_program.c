// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include "bit_count_fixture.h"
SEC("syscall") int bit_counts(struct bit_count_context *s)
{
 unsigned int narrow=s->input;
 unsigned int nz32=narrow?narrow:1;
 unsigned long nz64=s->input?s->input:1;
 s->counts[0]=clz32_zero(narrow);
 s->counts[1]=ctz32_zero(narrow);
 s->counts[2]=clz64_zero(s->input);
 s->counts[3]=ctz64_zero(s->input);
 s->counts[4]=clz32_nonzero(nz32);
 s->counts[5]=ctz32_nonzero(nz32);
 s->counts[6]=clz64_nonzero(nz64);
 s->counts[7]=ctz64_nonzero(nz64);
 s->counts[8]=pop32(narrow);
 s->counts[9]=pop64(s->input);
 s->counts[10]=div32_5(narrow);
 s->counts[11]=div32_7(narrow);
 s->counts[12]=div32_high(narrow);
 s->counts[13]=sdiv32_5(narrow);
 s->counts[14]=sdiv32_neg7(narrow);
 s->counts[15]=rem32_5(narrow);
 s->counts[16]=srem32_5(narrow);
 s->counts[17]=mask32_immediate(narrow);
 s->counts[18]=mask32_register(narrow,s->input>>17);
 s->counts[19]=mask64_immediate(s->input);
 s->counts[20]=mask64_register(s->input,s->input>>17);
 s->counts[21]=div32_chain7(narrow);
 s->counts[22]=div32_chain19(narrow);
 s->counts[23]=shrink64(s->input);
 s->counts[24]=shrink32(narrow);
 return 0;
}
char _license[] SEC("license")="GPL";
