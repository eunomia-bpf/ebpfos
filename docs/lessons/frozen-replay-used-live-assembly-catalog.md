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

The artifact-only comparison omitted an actual input producer. This is an
observed ablation/measurement error, not stale cache reuse: the compiler
cache correctly sees the changed prepared IR and recomputes its outcomes.
An identical canonical input list and compiler-artifact difference alone did
not establish that only one plugin affected the experiment.

## Options and trade-offs

Rebuilding the live catalog follows current source changes but cannot isolate
a plugin when other lanes modify that producer. Freezing every catalog source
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
and descriptor BTF. [Design P9](../design.md) owns content-addressed reuse;
[AGENTS.md](../../AGENTS.md) owns honest measurement and canonical disk policy.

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

Compare the actual prepared input and complete inventory before attributing
an artifact-only replay. Freeze the generated producer output used by the
baseline, rather than inferring unchanged input from the canonical filenames.

## Related lessons

[Offline cache validity](offline-cache-validity.md), [watcher input coverage](compiler-watcher-input-omission.md), [frozen compiler layout](frozen-compiler-header-layout.md).
