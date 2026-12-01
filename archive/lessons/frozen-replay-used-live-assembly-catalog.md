# A frozen compiler replay rebuilt a live generated input

Freezing compiler binaries and canonical assets did not freeze the generated
assembly input consumed by the whole-image comparison.

## What happened

On 2026-10-10 [0b046918b](https://github.com/eunomia-bpf/ebpfos/commit/0b046918bdc19d7520d5e5970a92e68025566962)
recorded that the initial `152947` replay restored the completed `132432` compiler snapshot
and changed exactly `loop-counts.so`; its canonical IR/BTF/image identity
matched. Its prepared inventory nevertheless gained eleven assembly-derived
helpers: 21,309 became 21,320, with 344 becoming 355 auxiliaries. The assembly
catalog SHA changed from `20ea6459…` to `4e4d1e22…`; the original ELF SHA stayed
unchanged. `run_once` had invoked the live catalog preparer after restoring
the compiler artifacts. The replay was stopped during compilation, before
KVM, and supplies no completed single-plugin timing or admission delta.
[Observed drift, repair analysis and CSV](../history/wk-runs/wk-20261010T152947Z-prepared-input-repair.md).
Raw: `results/wk-20261010T152947Z/`.

The original start analysis is marked with this later invalidation. The
completed canonical `132432` result remains 13,932 compiled, 2,904 own-body
admitted and 2,696 closure-complete, with zero losses; its actual stock audit
is separate from this interrupted diagnostic.

## Root cause

The October 11 [stable input-location control and CSV](../history/wk-runs/wk-source-inputs-20261011T004612Z.md)
records a related ordinary-run failure: `222602` and active `002309` have the
same actual compiler artifacts and canonical inputs, and all 21,330 compile
outcomes reuse their keys, but timestamped source-object locations change the
catalog and full prepared-image hashes. Complete assembly reports differ only
by that directory prefix. Image assembly/binding/preparation and extraction
therefore execute again; field-binding report differences are not declared
equivalent. Automatic restoration now addresses the 29 actual assembled
objects by sorted relative names and body bytes, publishing them atomically
under one stable generated-input directory. Two real C++ rebinding/catalog
controls at different output directories produce identical bytes/hash and
match the active catalog except for that location; all 496,016 object bytes
match. Same-size byte and name changes get distinct input locations in two
host tests. This changes input storage, not source selection/lifting, and
claims no KVM gain or completed changed-rule speedup. The first new location
requires a fresh derived-input key; later unchanged preparation can reuse it.
The sole watcher will adopt the already-watched preparation script next.

The artifact-only comparison omitted an actual input producer. This is an
observed ablation/measurement error, not stale cache reuse: the compiler
cache correctly sees the changed prepared IR and recomputes its outcomes.
An identical canonical input list and compiler-artifact difference alone did
not establish that only one plugin affected the experiment.

## Options and trade-offs

Rebuilding the live catalog follows current source changes but cannot isolate
a plugin when other workstreams modify that producer. Freezing every catalog source
and raw asset would duplicate preparation and expand snapshot maintenance.
The completed baseline already retains its generated prepared IR in the
content-addressed output cache. Restoring that derived input preserves the
actual baseline bodies, call graph and source bindings without copying a
canonical IR/BTF/image asset or inventing a callee body. The retained input
preserves the same Linux bodies and bindings; it does not make any of them
acceptable to the stock verifier. Restoring it reduces preparation effort for
the ablation, at the cost of retaining a derived output and its context. The
host clocks below measure that repair only; runtime performance and the full
replay's latency remain unmeasured. This follows the design's cached compiler
work and accurate source-denominator measurement without adding a safety gate.

## Decision and rule location

Plugin replays now restore the baseline's generated prepared input and its
producer reports. Ordinary preparation records that output's hash/context;
compact retention preserves the reference. Missing/damaged output or changed
canonical context fails rather than falling back to a live producer. The
future stock/L1 comparison still prepares against its matching changed image
and descriptor BTF. [Design P9](../../docs/design.md) owns content-addressed reuse;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest measurement and canonical disk policy.

The actual host control restores the 141,270,996-byte generated input in
1.643995 seconds and independently reads back all 21,309 inventory rows in
16.335512 seconds: all 8,173,020 inventory bytes and the complete prepared
input match. It makes zero compiler-stage or KVM calls and is not an
incremental end-to-end clock. All 114 host tests pass, including context and
missing-output refusals. The retained first suite failure was a stale watcher
fixture missing already watched external assembly scripts; only the fixture
was repaired. A first private control omitted its result directory and
failed before the full inventory check; its clock is not promoted. These
failed diagnostics and corrected evidence remain in the same raw control.

## Notice it early

The later 2026-10-10 corrected invocation, published in
[fc28346bd](https://github.com/eunomia-bpf/ebpfos/commit/fc28346bd702655db2f1c2ea6610931896db8baa),
actually restores the complete prepared-input hash and all 21,309 inventory
rows/8,173,020 bytes, then changes only the one plugin artifact. This closes
the start-input comparison, not the pending complete replay clock or stock
delta. [Start analysis and CSV](../history/wk-runs/wk-20261010T155611Z-start.md).
Its active payload stays intact. The invalid attempt's separately published
[cleanup and CSV](../history/wk-runs/wk-20261010T152947Z-cleanup.md) remove
4,371 generated/control files, 826,915,322 bytes, after the repair evidence
was pushed. Compressed partial rows, actual controls and diagnostics survive;
ZIP bundling checks original gzip member bytes before deleting duplicates.
This is retention work, with no new compiler-stage or KVM load. The remaining
partial 3,342 rows/2,068 emitting bodies do not become a complete result.

The later completed `155611` comparison, published on 2026-10-10 in
[33bcb798e](https://github.com/eunomia-bpf/ebpfos/commit/33bcb798e) and
[dadfb9a52](https://github.com/eunomia-bpf/ebpfos/commit/dadfb9a52), now supplies
the previously pending clock and stock delta. The actual prepared source
and all 21,309 inventory rows match the baseline; only `loop-counts.so`,
containing two passes, changes. The comparison takes 1,520.383 seconds / 25.34
minutes including report/audit: six own-body gains and one loss, net +5,
with no closure gain and one closure loss (`tk_xtime_add`). There are 13,696
reused records and 379 fresh KVM loads; entries are never executed.
[Completed analysis and CSV](../history/wk-runs/wk-20261010T155611Z-delta.md).
This is a completed prior-plugin diagnostic, not the canonical current-source
headline: the canonical 13,932/2,904/2,696 stays unchanged. It establishes no
isolated heuristic attribution or causal speedup over the earlier 35.10-minute
control with a different prepared baseline. The few-minute goal remains unmet.

The later [5008f73cb artifact diagnosis](https://github.com/eunomia-bpf/ebpfos/commit/5008f73cb9a1445284c692974c51e8e7aa37467d),
2026-10-10, separates the deliberately prior plugin from the current rule.
The [U analysis and five-row artifact CSV](../archive/experiments/u-imports/subtraction-loops-20261010.md)
read back the saved hashes: canonical `132432` uses `fcdfd7aa…`, while replay
`155611` uses `87d2925b…`. The earlier host registration check accepts
`ebpfos-subtraction-loops` only in the canonical artifact; it was not rerun
for this readback. Replay's `tk_xtime_add` rejects at instruction 35,
matching the deliberately older control. Current-source `162136` restores
the canonical artifact, with its verdict pending at this source cut. This
diagnoses a replay loss without claiming a regression in the current source,
a new U gain or a repaired prior artifact. Inferred trade-off: preserving the
older artifact makes the ablation reviewable but requires keeping intentional
feature losses separate from production regressions and from the plugin's
other heuristic changes. No additional compiler or KVM run occurred.

The [current-source start and CSV](../history/wk-runs/wk-20261010T162136Z-start.md)
then record six changed compiler artifacts and zero canonical input-hash
changes. That invocation has no completed result at this review's cutoff;
the source Git head alone does not name all shared uncommitted inputs. This
later chronology does not turn either the invalid attempt or the repaired
host control into KVM execution, and it grants no typed-store or bootstrap gain.

Compare the actual prepared input and complete inventory before attributing
an artifact-only replay. Freeze the generated producer output used by the
baseline, rather than inferring unchanged input from the canonical filenames.

## Related lessons

[Offline cache validity](offline-cache-validity.md), [watcher input coverage](compiler-watcher-input-omission.md), [frozen compiler layout](../../docs/dev/lessons/frozen-compiler-header-layout.md).
