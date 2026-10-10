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

The 2026-10-04–05 [V whole status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/STATUS.md) reclassified eight, then nine scalar failures from source type-loss to compiler-generated arena-allocation origins using the rejected register's actual trace. Merely finding an arena call was insufficient: `proc_self_get_link` remained a data-map origin. The [field-recovery record](https://github.com/eunomia-bpf/ebpfos/blob/8bcda900/experiments/v-verifier/TYPE-FIELD-RECOVERY.md) also retained six missing attachment-BTF causes before a generic load-cleanup message, with three parser regressions. [Call-type records](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-CALL-TYPES.md) preserve the cause preceding generic invalid-caller-argument summaries. Raw: `results/v-type-lowering-20261004.tar.gz`, `results/v-type-flow-20261005.tar.gz`, and the call-type report's raw paths. These are diagnostic corrections, not new admissions. Inference: category/summary matching displaced the causal instruction or preceding specific diagnostic; origin and first-site parsing are needed before assigning compiler work.

On 2026-10-10 the first site in `__memcpy_flushcache` began with a supported MOV64 load, so its diagnostic said `MOV64rm`. A scoped C++ lowering probe found the actual refusal later in the same site: ordinary `MOVNTI_64mr`/`MOVNTImr` had no emitter rule, although protected stores already lowered. The generic ordinary-store rule compiles the original to 172 BPF instructions; its KVM load then stops at an unrelated missing `boot_cpu_data` binding. The representative family's old rule similarly reported its leading TEST64 opcode. [Report/CSV](../../experiments/p-asm-files/BATCH.md), raw `results/p-ntstores-20261010.tar.gz` (`pattern-failures.log`, `family-before.log`, `scoped-results.json`). The first source site is the ranking unit; its first MC opcode need not be the unsupported instruction. Inspect the full decoded sequence before assigning an opcode fix. The first host assertion also confused encoded BPF KOperation assembly with unlowered x86 assembly; final controls test the source opcode and operation metadata separately. Eight MC controls and 1,024 separate native/BPF KVM pairs pass, with stock null/bounds rejections; no original admission gain or concurrent-ordering proof.

The follow-up compiler repair retains the failed lifting attempt's MC opcode,
flags and reason on the residual source site, without running a second lifter
to diagnose it. A configured 22-function check changes 35 of 53 explanations;
six name a later opcode (CALL, CLWB or MOVNTI). Whole-function entry/SSA/frame
proofs have no single refused instruction, so their diagnostic must not name
the last emitted RET. After removing only this diagnostic metadata, the old
and new IR are byte-identical; a successful arithmetic/flag BPF object is also
identical. Thirty-three MC controls and fifty report tests pass. All 120 real
assembly entries still give 34 definitions, 47 aliases and 39 unavailable,
plus one call-context definition, with no lost definitions. [Report/CSV](../../experiments/p-asm-files/BATCH.md),
raw `results/p-mc-refusals-20261010.tar.gz`. These are host diagnostics, not
new stock admissions or executions; precise exception/CPU/storage requirements
retain their existing classification.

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
