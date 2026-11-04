# The summary omitted newly executed policy tests

Adding tests to an execution target does not automatically update its report. A passing aggregate can omit the cases a reviewer needs to assess, even when the raw tests really executed.

## What happened

The [June 14 report integration record](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-14-policy-report-gate-implementation.md) found phase1 executing kvm-policy-load and kvm-policy-semantic while its report still covered only older artifacts. The repaired report read and displayed the existing policy-load.jsonl and policy-semantic.jsonl, their cases, summaries and failures. Re-reporting `results/phase1/20260614T045335Z-a476f6e2/` passed with zero recorded policy failures. This was a reporting repair using already executed tests, not a fresh KVM run or newly established full-workload result.

## Root cause

The 2026-10-12 [protected-CALL differential/CSV](../../experiments/p-asm-files/protected-call-20261012.md)
repeats this integration trap: the runner completed native/BPF comparison and
load-only admission, then raised `KeyError: protected-calls` while writing the
instruction list. Adding the family to that list repairs future reporting.
The corrected original summary statement was executed against the retained
1,024 equal pairs, with return invariants rechecked, without another guest.
The failed runner exit remains in `results/p-protected-call-20261012/family-final-run.log`;
`family-final/summary-recovery.json` records that separate recovery.

The execution dependency graph and report’s selected artifact set evolved separately. The report directly identifies the omitted executed files.

## Options and trade-offs

Updating the report around the actual added cases costs modest orchestration effort and exposes their real results. Publishing only an aggregate is simpler but conceals what ran; demanding unrelated provenance lists creates work without repairing this omission. A report must also distinguish absent tests from executed failures. These old custom-program tests change no current Linux fidelity or stock-admission status and establish no performance delta.

## Decision and rule location

The historical report included the executed policy cases and retained smoke-scale scope. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) own accurate run claims.

## Notice it early

When adding an executed test, follow its result to the user-facing report. Check a case failure and an absent artifact independently; count and describe the operations actually observed.
