# Source NULL checks at pointer stores — 2026-10-12

The C++ writer analysis now asks whether a source pointer is nonzero **at the
store**, using the function's dominator tree. Previously it queried the value
without an instruction context and missed a source NULL comparison guarding
that store. For Linux IR that permits address zero, an explicit dominating
comparison supplies nonzero address bits even when LLVM declines its ordinary
nonnull inference. Neither result establishes a pointee or its lifetime.
No source instruction, read permission, field authority or verifier budget
changes. Annotations: **0 added / 1 total**.
[Extracted results](guarded-writer-facts-20261012.csv).

The old analysis fails the guarded-source control: two source writers, one
nonzero candidate and one maybe-NULL write. The repaired analysis finds two
nonzero candidates. All **31** pointer-fact controls and **nine** bounded-writer
controls pass; repeated outputs are deterministic and inputs stay unchanged.
Wrong-value, nondominating and later checks do not supply evidence. Guarded
integer addresses, loaded pointers and call results retain their separate
unproved origins. Effective fields remain nullable in every control.

An initial repair using only contextual LLVM nonnull inference still missed
the address-zero-permitted control. Its explicit source comparison supplies
the missing address evidence. That compilation also drops an unrelated
nonnull parameter attribute; the corrected control guards both writers in
source. The initial failed products and log are retained, as is the expected
failure with the old tool.

The representative differential compiles the same guarded-store C source for
eBPF and native Linux and runs them in separate four-CPU KVM guests. All
**2,048/2,048** records match: a zero value skips the store, other values update
the selected slot, the other slot and both neighboring markers stay intact,
and five input words remain unchanged. The eBPF program admits at **31**
processed instructions with unchanged limits. These private address
representations are never dereferenced; this is not a kernel-pointer,
publication or lifetime test. The table now records the guarded source
argument as a nonzero candidate, while integer writers, NULL initializers and
unresolved effects keep the field nullable. The shared executor's default
bounded-NULL-store mode retains its original expected effects.

Seven paired, selected queries cover `prb_init`, `setup_log_buf`,
`setup_zone_pageset`, `zone_pcp_init`, `zone_pcp_reset`, `_prb_read_valid` with
its real callees, and `__mod_zone_page_state`. All five tables are identical
before and after this repair. The source ring reader has no descriptor NULL
check; NULL initialization and unresolved constructor value/lifetime and
publication obligations prevent a non-null field assertion. Zone's selected
prepared IR retains its original pointer load and variable GEP; numeric
pointer recovery is unnecessary. No original functions were loaded again in
this accounting step. **Zero original admission gains** are claimed.

WK has now measured the preceding variable-GS rule `d9c3b9318` in its
[containing scoped run](../../archive/history/wk-runs/wk-hubs-20261012T052253071530Z.md):
fixed six-hub delta **+1 compiled / +0 admitted / +0 closed**. Zone compiles
and rejects nullable memory access; ring still rejects arithmetic on a
nullable untrusted descriptor. That run is on image `2038aa1b6991`, not the
differential image below. WK's
[containing check of this writer repair](../../archive/history/wk-runs/wk-hubs-20261012T060139233292Z.md)
now confirms six-hub delta **0/0/0**, with no diagnostic changes.
No whole-image batch was run by U.

LLVM **18.1.3**; frozen preceding U analysis headers plus this C++ change;
fixture-free L1 **35c68d729ed4**, image **1d1d9af62b94**, matching BTF
**ed0d10932447**; separate canonical native image **b068d04e3e74**. Full
execution identities are in the CSV. Canonical IR, BTF and images remain in
place. No kernel change was made.

Raw `results/u-core-nullability-20261012/` contains compressed build/control
logs, both KVM serial logs and output archives, and
`source-and-products.tar.gz` with the frozen analysis source, selected inputs,
tables, executables and recipes. Core admission and checked construction,
publication and lifetime inference remain open.
