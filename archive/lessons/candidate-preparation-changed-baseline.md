# Candidate preparation made the old compiler appear repaired

A comparison changed the compilation rule but supplied both arms with
declarations prepared by the candidate. Preparation already carried the new
callback-argument representation, so the nominal baseline emitted too. The
comparison no longer tested the original compiler's actual input contract.

## What happened

On 2026-10-10, the [known-relay analysis and CSV](../../experiments/v-verifier/CODE-FORWARDING-20261010.md),
published in [commit `ca69f1be`](https://github.com/eunomia-bpf/ebpfos/commit/ca69f1be7992ea6d990fa3f3d9066658235ac784),
retained a misleading shared-preparation comparison for
`irq_domain_set_info`: both versions emitted when given candidate preparation.
Rebuilding each arm's own declaration descriptions from the same three
original Linux bodies restored the contrast. The old arm failed unsupported
stack arguments; the relay extension emitted. Raw
`results/v-code-forwarding-20261010.tar.gz` retains `irq-baseline/`,
`irq-original/`, `irq-final/` and their actual compilation logs.

This is a scoped LLVM 18.1.3/BPF v3 compilation comparison. Handler
dependencies remain blockers, so neither a new Linux-body admission nor a
whole-image gain follows. The separate six-export relay control verifies at
118 processed instructions and matches 4,096 native/eBPF KVM pairs; those
executions validate representative transport rather than the Linux root.
The report's CSV preserves canonical native/stock and test-run #108 image
identities, development failures and pending WK credit.

## Root cause

Preparation is part of the compiler pipeline: it creates physical argument
descriptions consumed by later stages. Holding prepared declarations common
was not holding the source common; it substituted an after-rule intermediate
for the baseline's own output. The report directly records both comparisons.
The explanation is a pipeline inference from those inputs and outcomes,
without an invented stock-verifier failure.

## Options and trade-offs

Sharing prepared units reduces host work and can isolate a later stage when
preparation is independent of the changed rule. Here it hides an upstream
ABI change. Preparing each arm with its own frozen compiler costs extra host
work but compares the complete transformation on unchanged Linux bodies.
Explicitly labeling the common-preparation trial as a stage diagnostic keeps
its narrow result useful. Freezing more derived files increases disk use;
small declaration descriptions and compressed tools suffice without copying
canonical IR/BTF/images. None of these orchestration choices changes stock
semantics or measures product performance. They fit
[design P2/P4/P9 and Measurement](../../docs/design.md).

## Decision and rule location

The [published comparison](../../experiments/v-verifier/CODE-FORWARDING-20261010.md)
retains each version's actual preparation and the earlier misleading attempt.
[Design Measurement](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own honest
compiler inputs and results. No new identity gate is needed: the observed
bug concerns the actual generated declarations. WK still supplies admission
credit for a containing run.

## Notice it early

The [core integer-return follow-up and CSV](../../experiments/v-verifier/CORE-TIME-RESULT-20261010.md)
also records inventory IDs belonging to their prepared input: selecting WK's
`12998` (`exact_lock`) from canonical unprepared IR instead extracts `cdev_put`.
Its saved `source/id-selection.csv`, command and derived body retain that host
diagnostic. The actual time-return comparison selects the canonical function
by name; no wrong-ID body is credited or executed.

Locate the earliest stage changed by the proposed rule and inspect the
intermediate declarations consumed by each arm. If the old arm suddenly
passes with new preparation, replay it with its own source-derived outputs
before attributing a repair. Preserve both attempts and separate emission,
stock admission and execution.

## Related lessons

- [Analyzing source uses before callee rewriting](callee-rewrite-invalidated-caller-use-analysis.md).
- [The current baseline already admitted the target](current-baseline-before-candidate.md).
- [Compiler recipes and measurement cohorts drifted](measurement-identity-drift.md).
- [Cached source binding reports](cached-source-binding-reports.md).


The October16 [bulk scalar-load selection](../experiments/p-asm-files/native-field-bulk-20261016/selection.csv) repeats prepared-unit ID drift: old WK074400Z ID3993 extracts `sched_dl_do_global` from WK084732Z; the latter inventory places `sched_rt_handler` at3990. The wrong selection receives no gain or execution credit. Fresh name inventory and the actual selected definition establish the corrected scoped input; both diagnostics remain under `results/p-native-field-bulk-20261016/`.
