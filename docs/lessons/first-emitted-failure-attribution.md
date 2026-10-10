# A later assembly failure displaced the first reported blocker

A function may contain several unresolved assembly sites. Ranking a familiar
later diagnostic instead of the first emitted failure can assign the wrong
compiler work and owner, even when every raw message is retained.

## What happened

On 2026-10-10 [895fe045](https://github.com/eunomia-bpf/ebpfos/commit/895fe045)
found WK's report searched all assembly diagnostics for exception recovery
before considering an earlier GS site. Read-only replay of retained compiler
logs changed 349 labels and 238 owners. `copy_from_kernel_nofault` correctly
starts at U's typed CPU binding rather than its later exception obligation.
Raw: `results/p-core-rmw-20261010.tar.gz`; the
[assembly rounds](../history/2026-10-10-p-asm-files-rounds.md) retain the
report and limits. Forty-eight report tests passed, including reversed
diagnostic-order controls. No code-generation batch was rerun for these counts.

## Root cause

The parser's category preference overrode emitted diagnostic order.
`RequireLowered` reports source sites in order; selecting an exception
anywhere in the text did not preserve the stated first-failure convention.
The correction identifies the first emitted refusal, not a universal proof
that later sites become harmless after it is repaired.

## Options and trade-offs

Category-first parsing is simple but makes owner/rank tables misleading.
Parsing the first emitted site preserves that reporting meaning at low
orchestration effort, while retaining all later obligations in raw logs.
A complete crossed idiom/failure table is useful for expected-gain analysis
but needs more data and must not replace a clear first-failure column.
[Design P9](../design.md) requires fixing shared causes at scale; reporting
alone changes neither Linux semantics nor what the stock verifier accepts.
The relabelled rows establish no speedup or new admission.

## Decision and rule location

[WK compiler_cause](../../experiments/wk-whole-kernel/report.py)
now preserves the first emitted assembly site. [Implementation lane rules](../implementation.md)
owns cause-ranked work and WK's full batch; no new compiler rule or safety
gate is added by the diagnostic correction.

## Notice it early

Use controls containing multiple distinct diagnostics and reverse their
order. Compare first-site text with the published cause and owner. Keep
raw-only reclassification distinct from a fresh compiler or verifier run,
and account for later blockers before predicting admission gains.

## Related lessons

[Failure-cause clustering](failure-cause-clustering.md),
[mandatory low-frequency causes](cause-table-mandatory-blockers.md),
[MC rule versus image binding](mc-rule-without-image-binding.md),
[zero-gain probes](zero-gain-probes.md),
[unmeasured load-group bodies](missing-load-group-bodies.md).
