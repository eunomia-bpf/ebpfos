/* SPDX-License-Identifier: GPL-2.0-only */
/* Same caller/callee expressions in separately compiled native/BPF guests. */
static BODY_NOINLINE void frame_child(unsigned long long seed,unsigned kind,
                                     volatile unsigned long long *parent) {
 volatile unsigned long long words[16];unsigned bad=0,parent_bad=0;
 BODY_UNROLL
 for (unsigned i=0;i<16;i++) words[i]=seed+0x100+i;
 cross_frame_sync(kind?1:0);
 BODY_UNROLL
 for (unsigned i=0;i<16;i++) {
  bad|=words[i]!=seed+0x100+i;
  parent_bad|=parent[i]!=seed+i;
 }
 if (!kind) cross_frame_sync(2);
 struct frame_cell *cell=body_cell();
 cell->child_calls++;cell->child_errors+=bad!=0;cell->parent_errors+=parent_bad!=0;
}
static BODY_NOINLINE void frame_body(unsigned long long seed,unsigned kind) {
 volatile unsigned long long words[16];unsigned bad=0;
 BODY_UNROLL
 for (unsigned i=0;i<16;i++) words[i]=seed+i;
 frame_child(seed,kind,words);
 BODY_UNROLL
 for (unsigned i=0;i<16;i++) bad|=words[i]!=seed+i;
 struct frame_cell *cell=body_cell();cell->calls++;cell->local_errors+=bad!=0;
}
