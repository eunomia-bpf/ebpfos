# Kernel notices interrupted structured guest records

An otherwise complete guest run can emit a structured record split by asynchronous kernel console text. Dropping the damaged record loses cases; filtering all notices can erase real failures. A repaired parsing view must remain distinguishable from the untouched raw output.

## What happened

On 2026-10-10 [bd4006ce](https://github.com/eunomia-bpf/ebpfos/commit/bd4006ce) recorded printk interruptions in two futex address-reuse records. The analysis records the exact four removed notices and reconstructs only its parsing view; all 36 cases remain checked. The guest also reported unstable TSC from inter-CPU skew, and its timing outliers were retained. Raw: `results/px1-futex-address-reuse-20261010a/console.log.gz`, `analysis.json`; [retained report](../history/2026-10-10-proto-futex-address-reuse-rounds.md).

[48b5b01e](https://github.com/eunomia-bpf/ebpfos/commit/48b5b01e) recorded four exact printk notices splitting three records in the later unmapped-waiter run. Reconstruction again affects only the parsing view, including recording removed shutdown messages; every case and outlier stays accounted for. Raw: `results/px1-futex-unmapped-waiter-20261010a/console.log.gz`, `analysis.json`; [retained report](../history/2026-10-10-proto-futex-unmapped-waiter-rounds.md). Neither correction is an additional experiment or an admission result.

## Root cause

The shared serial stream interleaved kernel messages with controller output. A line boundary in that stream did not reliably delimit the controller's own records. This is distinct from a malformed controller value or an incomplete guest case.

## Options and trade-offs

Discarding damaged rows is easy but changes the experiment's scope. Silencing or broadly filtering kernel output can hide failures and clock warnings. Exact recorded reconstruction costs small analysis work and preserves auditable raw evidence; an ambiguous reconstruction should remain unresolved. Separating machine-readable output from the console could reduce future ambiguity at additional harness effort. These options change neither Linux behavior nor stock semantics nor measured kernel runtime; they protect the interpretation required by [Design Measurement](../design.md).

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns raw KVM output and honest limits. The prototype analyses retain the unchanged compressed consoles, exact notice lists and complete-case checks. This lesson adds no broad log-suppression or admission rule.

## Notice it early

Match every expected case before publishing totals, inspect the raw bytes around parser failures, and record every exact removed insertion. Keep clock warnings and outliers with the analysis and distinguish reconstructed parsing from original evidence.

## Related lessons

[Guest output attribution](guest-output-attribution.md), [report field quoting](report-field-quoting.md), [late futex waker](px1-futex-address-reuse.md), [unmapped futex waiter](px1-futex-unmap-registration.md), [early clock resolution](early-boot-timing-resolution.md).
