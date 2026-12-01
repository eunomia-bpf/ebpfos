# A typed helper result did not prove single-instruction emission

A helper contract can supply a verifier-typed pointer without demonstrating the end-state machine operation. Admission and emitted instruction semantics are separate observations.

## What happened

On 2026-10-10 [84fbdb97](https://github.com/eunomia-bpf/ebpfos/commit/84fbdb97) exported typed-memory JIT bytes that call `this_cpu_ptr`; its native body uses a GS load plus add. Current-task typing used an ordinary helper contract and did not exercise the dedicated single-GS emitter. [The report](../../tests/typed-kernel-memory/README.md) explicitly withholds single-GS KOperation credit. Evidence: full-width BPF/JIT exports in `results/u-typed-memory-20261010.tar.gz`. Per-CPU writes were load-only; only the device graph control executed 64 comparisons.

The subsequent direct current-task KOperation control exports a JIT containing
one `mov %gs:...,%rax`, followed by the original inlined `task_prio` load and
subtract. Five priority results match separate four-vCPU native/BPF guests.
The canonical global-call variant rejects with `reference type('STRUCT
task_struct') is ambiguous`. These are distinct admission outcomes, not a
general memory-model result. The current-task-only compiler binding was held
and removed; the combined write-model decision remains negative. Raw:
`results/u-current-task-control-20261010.tar.gz`; [combined verdicts](../history/idioms/kernel-writes.md).

## Root cause

The diagnostic established a pointer contract through an existing helper, while the emitted dependency still contained that helper call. Its success did not test the intended single-instruction path.

## Options and trade-offs

Helpers cheaply isolate a typing question, but counting their native bodies as compiled kernel code would violate P1. A faithful KOperation needs the actual instruction/proof emission plus CPU-context and bounds obligations; that costs compiler/substrate work. Retaining the control’s narrower scope preserves P3/P4 evidence without silently adopting a native import. P6 requires measuring the actual emitted path; no single-instruction cost was measured here.

## Decision and rule location

[Design P1, KOperations and P7](../../docs/design.md) own the product requirement. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest real identities and prohibits native fallback product paths.

## Notice it early

Inspect loaded JIT bytes and reachable helper bodies, not just LLVM names or BTF return types. Keep typed admission, source execution and KOperation emission in separate result columns.

## Related lessons

[The later canonical global BTF control](canonical-global-btf-ambiguity.md) records actual single-GS emission with an inlined source body and the separate global-call failure. It does not turn this earlier called-helper result into single-instruction emission.

[koperation scalar and irq token](koperation-scalar-and-irq-token.md), [native imports](native-imports.md), [percpu instance arrays](percpu-instance-arrays.md).
