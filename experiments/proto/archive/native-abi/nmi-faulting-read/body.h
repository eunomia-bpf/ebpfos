/* SPDX-License-Identifier: GPL-2.0-only */
/* Shared arithmetic and live local checks, separately compiled for each guest. */
static BODY_NOINLINE unsigned read_child(const void *address,struct read_answer *answer,
                                    volatile __u64 *parent,__u64 seed)
{
 volatile __u64 words[16]; unsigned i,errors=0;
 BODY_UNROLL
 for(i=0;i<16;i++)words[i]=seed+32+i;
 read_one(address,answer);
 BODY_UNROLL
 for(i=0;i<16;i++)errors+=words[i]!=seed+32+i || parent[i]!=seed+i;
 return errors;
}
static BODY_NOINLINE void read_body(const void *address,unsigned index,__u64 seed)
{
 volatile __u64 words[16]; struct read_answer answer={READ_INITIAL,1,0}; unsigned i;
 BODY_UNROLL
 for(i=0;i<16;i++)words[i]=seed+i;
 answer.local_errors+=read_child(address,&answer,words,seed);
 BODY_UNROLL
 for(i=0;i<16;i++)answer.local_errors+=words[i]!=seed+i;
 struct read_cell *cell=body_cell(index);
 cell->calls++;cell->local_errors+=answer.local_errors;
 cell->value=answer.value;cell->status=answer.status;
 cell->errors+=answer.value!=expected_value(index) || answer.status!=expected_status(index);
}
