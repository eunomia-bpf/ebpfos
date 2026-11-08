# One nullability fact for every writer of a BTF field

The compiler now groups pointer-field facts by the BTF struct declaring the
member. A write through an enclosing struct and a write through its embedded
struct contribute to the same field. Array instances share that field, and
all elements of a pointer-array member share its obligation. Original
destination views stay in the source authority table; three appended columns
identify the common field. No source IR, scalar authority, load authority or
verifier type changes. **Annotations added 0; total 1.**

The old table split `child.pointer` writes through `wrapper` from writes
through `child`. A focused counterexample has a non-null direct writer and a
NULL enclosing writer: these previously became separate candidate records.
The corrected record contains both writes and remains nullable. Five new
controls cover embedded views, arrays, initializers, partial writes and
multidimensional pointer arrays. Twenty existing pointer-origin controls and
thirty scalar-authority controls pass, with deterministic reports and
byte-identical input IR.

Five actual source functions are checked, selected from WK's `210138Z`
prepared source: `prb_init`, `setup_log_buf`, `setup_zone_pageset`,
`zone_pcp_init`, `zone_pcp_reset`. Their scalar/load authority and source-site
reports are byte-identical between compiler versions. Ring construction and
initializer facts now name `prb_desc_ring.descs`, `prb_desc_ring.infos` and
`prb_data_ring.data`, matching the readers' views. Both the static initialized
ring and zero-initialized dynamic ring remain in the initializer records;
the latter contributes NULL. These scoped records are not an image-wide
writer census and cannot prove publication or justify a non-null annotation.
Zone allocation and boot-template writers retain their prior classifications.

This step repairs compiler accounting; **zero admission credit and no new
KVM execution**. Existing instruction-family differentials are unchanged,
not rerun or attributed to this compiler accounting change. The approved memory rule
still needs checked construction/publication and every image writer before
read promotion. `_prb_read_valid` retains its real nullable-descriptor failure;
`__mod_zone_page_state` retains its dynamic-index/producer obligations.
WK's next containing run alone measures compiler admission movement.

LLVM 18.1.3; matching L1 BTF `3fde97bea`, used in place. Raw compressed
host controls, paired core reports, scoped IR and compiler recipe:
`results/u-field-identity-20261011/`. [61-row extract](pointer-field-identity-20261011.csv).
No whole-image compile/load batch ran; no canonical IR, BTF or image was copied.
