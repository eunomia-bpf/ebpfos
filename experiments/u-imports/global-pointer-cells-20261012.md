# Closed global pointer cell source facts

The shared argument analysis now consumes non-null address facts from closed
original global pointer cells. The compiler checks the initializer, every
full-width writer, finite strong-object targets, ordinary loads and every use
of the cell's address. This adds source evidence for a checked argument
contract; loading pointer representation bits does not create a verifier
pointer or certify fields of the target object.
[C++ cell analysis](../../tools/componentizer/idioms/image_global_pointer_cells.h),
[CSV](global-pointer-cells-20261012.csv).

Private definitions close by default. A complete image may also close hidden,
dso-local definitions; public/interposable/weak/undefined storage stays open.
NULL construction states, integer addresses, escaped cells, partial/bulk
writes, atomic/volatile cell accesses, unbounded/crossing footprints and opaque
writers refuse. Exact unrelated writes must fit their own complete object
before they can be discarded. Wider checked offset arithmetic rejects wrapped
GEP calculations. Unresolved external/indirect calls remain potential writers
even with optimization-only memory attributes. Actual loads and fences are
read/ordering operations, while their volatile/atomic cell uses still refuse.
Empty compiler barriers emit no machine writes. Other assembly remains open
unless an independent effect proof closes it; the production integration
retains that conservative refusal.

The read-only table adds `--global-pointer-cells FILE`, retaining each cell's
loads/stores, initializer/writer source facts, closure, target count and refusal.
The same source facts run before extraction in image preparation. No LLVM
optimization non-null attribute, field reader promotion, trust, lifetime or
phase grant is emitted. Every actual global call still satisfies the existing
verifier argument checks.

Raw: `results/u-global-pointer-cells-20261012/`; source inventory/BTF and host
controls in `results/u-image-nonnull-20261012/prb-global-*` and
`global-cell-host*`; priority source queries in
`results/u-zone-nonnull-source-20261012/`. All outputs are compressed.
**56 cell controls and nine integrated argument controls** pass without changing
printed input IR. Recollecting after a new NULL writer removes both load facts
and the prior inferred argument contract. The positive
fixture has one proved load and one generated checked non-null formal. A fresh
four-CPU KVM run admits its independent reader at **36 processed instructions**;
all **2,048 checked source verdicts** and both input words match separate native
Linux. The source compares the full 64-bit reader result with its expected
arithmetic value and returns failure on a difference; the driver records the
observed return and unchanged guard. Both stored object choices execute.

The before-optimization load-only object also admits at **41 processed
instructions**, without execution. The initial prediction that it would reload
scalar pointer bits was incorrect: the backend forwards the original pointer
from the store to the call, as the saved emitted verifier trace shows. The
final control checks that actual pointer flow. This supplies no typed-cell
reload or original-global binding claim. Only ordinary compilation follows
source analysis; custom facts are not LLVM undefined-behavior assumptions.
The initial fixture/prepare refusals and this first control expectation are
retained in `initial-*`, `before-load-fix-*` and `before-control-review-*`.
Read/ordering classification was repaired in the generic rule; the positive
fixture's unknown output store was removed because it remained a legitimate
possible cell clobber. The final source reports only its checked return.

A read-only canonical analysis reports **6,206 pointer cells**, **zero proved
loads**, and unchanged **813** argument candidates. `prb` has **46** ordinary
loads, **one** store, a non-null initializer and two fixed object targets. Its
machine writers remain open, so both its cell and argument-zero producer facts
remain unproved. The actual candidate image also lacks BTF VAR entries for
`prb`, both ring objects and both static backing arrays; real symbols still
exist. A source address fact alone cannot provide a typed original-global
binding or establish the dynamic ring's descriptor publication phase.

The zone's original `setup_zone_pageset` stores the `dereferenceable_or_null`
allocation result directly into its per-CPU field, without an intervening NULL
condition. [Three named current-source assignments](global-pointer-cells-20261012-zone-writers.csv)
include that allocation and two fixed boot-object stores; this is explicitly
not a complete writer census. The nullable allocation prevents a blanket field
promotion. Typed CPU producer, field phase/lifetime and valid zone index remain
required after the already compiled GS operations.

**65 argument / 29 assembly / 13 contract compatibility controls** also pass.
Both production reader and extraction tools build. The initial preparation
command mistakenly combined `--prepare` with a function selection; that mode
ignored the selection and wrote one full transformed module. This was no
compilation/admission batch, but it was broader preparation than intended.
The tool now refuses ignored selection/range/shard/inventory flags before
reading input. Three extraction tests, including eight rejection combinations,
pass. Corrected extraction selects only the actual zone/ring definitions,
retaining their real calls and original assembly. Those two small units are
saved separately; no original admission or execution is inferred. The full
temporary transformed module and its raw copy retired after analysis/CSV commit
`2f4447144` was pushed, reclaiming 208,547,701 bytes. The two selected units,
command logs, counts and hashes remain; `full-preparation-retirement.json.gz`
records the exact retired paths.

[Containing WK `2f4447144e1d`](../../archive/history/wk-runs/wk-hubs-20261012T162536424299Z.md)
completes thirteen real required units: twelve emit and four callee bodies
admit/close. Selected-hub delta **0/0/0**, with **zero diagnostic changes**,
on the same older image/BTF `5685a9928bbe`. Zone and ring retain their nullable
pointer refusals. This supplies containing non-regression feedback, without
isolated attribution or a hub gain. The new kernel's untrusted/non-null pair
remains separately measured by the actual source fixture above; this older
image does not establish its original-kernel rollout.
**Original gains 0; annotations added 0 / U total 1.**
