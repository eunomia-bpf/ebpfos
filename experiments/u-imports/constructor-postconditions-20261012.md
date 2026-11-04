# Pointer fields at constructor return

The compiler now computes an exact pointer field's value at every normal
return, for a source formal object or named global instance. This is the first
part of the priority ring/zone construction proof. A store-site nonzero fact
alone says neither what survives the whole constructor nor what a published
reader may load. [Rule and table interface](../../tools/componentizer/idioms/field-write-table.md#construction-values-at-normal-return),
[C++ analysis](../../tools/componentizer/idioms/pointer_field_postconditions.h),
[CSV extract](constructor-postconditions-20261012.csv).

The optional `--postconditions` output follows exact full-width pointer stores,
joins branch states and loops to a fixed point without a work cap, and discards
values after possible overlapping writes or calls. It does not use TBAA/scoped
alias metadata to declare fields disjoint. Source noalias contracts remain
conditional caller obligations. Partial/integer writes, bulk operations,
conditional atomic updates and opaque assembly lose the result. Saved SSA
instructions do not remain the same dynamic value after their defining block
is re-entered. Each nonzero-address result must hold at every normal return.
Integer address bits and unknown producers retain their distinct origins.

This is a sequential value analysis **conditional on exclusive object access**,
not a publication, lifetime or pointee proof. A later writer, capture or concurrent
mutation can invalidate a phase. Every row retains those obligations and has
`read_promotion=0`. Every existing field stays effectively nullable. No source
instruction, argument contract, read type, verifier rule or budget changes.
Annotations **0 added / 1 U total**; **zero original admission gains**. WK
containing check remains pending after this commit.

The scoped original writers expose the actual missing conditions:

- `prb_init` has descriptor, info and text-data assignments, followed by writes
  through its other formals. Those arguments have no disjointness contract;
  they can overlap the ring's fields. All three normal-return values remain
  unresolved. Source allocation NULL checks in `setup_log_buf` do not certify
  these callee aliases, independent entry contracts or publication state.
- `zone_pcp_init` supplies two nonzero source addresses from the original boot
  CPU objects. They are address facts only. Dynamic `setup_zone_pageset` and
  `zone_pcp_reset` each retain two unresolved values. None certifies the live,
  writable CPU object needed by `__mod_zone_page_state`.
- `_prb_read_valid` has the same descriptor/info reload followed immediately
  by indexed address formation before and after lowering. All seven original
  pointer NULL tests survive; none checks these fields. A reader check cannot
  be restored from absent source evidence. Actual NULL global construction
  remains counted in the old field facts.

**25 host controls** pass, including ten nonzero-address candidates, later
NULL, missing branch initialization, different branches, possible versus
source-disjoint aliases, partial/integer/bulk writes, readonly versus mutating
calls, atomic stores versus conditional compare-exchange, opaque readnone assembly, repeated/re-entered values, unreachable and
multiple returns. Inputs remain unchanged and results repeat exactly. Existing
**31 pointer-writer controls** pass. Paired before/final producers built from
the same frozen dependencies produce **25 byte-identical old tables**: scalar,
load, site, pointer and nullability tables for four original writers and the
representative fixture. The new output therefore grants no old permission.
Host analyses do not establish kernel execution or complete image coverage.

Real four-vCPU KVM guests execute a small C constructor and that same C source
on separate native Linux. It unconditionally copies one address word and clears
the other pointer slot; both neighboring markers and all five input words
remain unchanged. All **2,048 records** match, including zero/all-one/wrapping
bit patterns. The BPF program admits after **27 processed instructions**.
Its private static constructor is checked in caller context, not independently
as a global. Pointers are observed as private representation bits and never
dereferenced. This checks sequential constructor observations, not typed kernel
pointees, alias exclusion, concurrent publication or core execution. The source
fixture's new return rows identify its input value and literal NULL separately;
the caller remains unresolved because the analysis does not apply callee
summaries yet. No field promotion is inferred from the native comparison.

Raw: `results/u-constructor-fields-20261012/`, compressed commands, early host
include/member errors, complete compiler/header snapshots and before/final
producers, four selected original writer units, host outputs, source/ELFs,
KVM consoles/verifier output and all native/BPF records. LLVM **18.1.3**.
Representative ELF `2aae804517f8f77820f58be52e3a9238009b2277e140e11fed19470a3bc0d597`.
Actual L1 image `5685a9928bbedf5273911ddfdb66969e3463e3b04f451c930b74e3c2c1a9068b`,
matching queried vmlinux/BTF `654be62fb9da4098a096731fa63134001e7373b35bc753944ffd1c79163e266c`;
separate native image `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
`identities.json.gz` retains producer/executor identities; `unchanged-tables.json.gz`
retains all 25 byte comparisons. The native oracle is compiled from the actual
same C source, not a formula or mock. Canonical assets stay in place and no
whole-image batch runs.

The remaining compiler work is to apply checked callee summaries at real
calls, prove constructor argument production/disjointness, complete initialization
before every escape/publication, preserve that state in independently checked
readers, and join all later writers. Allocation bounds and modeled lifetime
remain separate. The [priority memory review](priority-memory-obligations-20261012.md)
retains the zone's recursive layout discrepancy and the ring's real NULL states.
The preceding [containing WK core check](../../archive/history/wk-runs/wk-hubs-20261012T132026325969Z.md)
reports fixed six-hub 0/0/0 with unchanged zone/ring nullable-pointer rejections;
it predates this analysis. No core admission is credited.
