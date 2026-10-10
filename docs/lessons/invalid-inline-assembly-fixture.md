# Invalid assembly constraints stopped a census fixture

A hand-written LLVM fixture can fail its own assembly constraints before the intended compiler analysis runs. That failure does not establish a limitation in Linux lowering or stock BPF admission.

## What happened

On 2026-10-06, the 8a6a710a assembly-output round recorded an initially invalid fixture constraint order, corrected it and retained the host diagnosis in `results/m2-idiom-memory-outputs-20261006.tar.gz`. The committed fixture’s mixed-output case uses `=r,=*m,r,*m,~{memory}`. Its test runner invokes LLVM verification before the census and compares normalized IR before/after. The corrected round passed 29 host fixtures; it executed no new KVM run. The report does not preserve the initial invalid sequence in the committed fixture, so this review does not invent that sequence or an exact error string. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [committed fixture](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a/tools/componentizer/idioms/fixture.ll).

## Root cause

The initial synthetic input violated LLVM’s constraint ordering. Inference: the intended destination-operand experiment was blocked by fixture construction, before it could diagnose the analysis under test. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [committed fixture](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a/tools/componentizer/idioms/fixture.ll).

## Options and trade-offs

Repairing the fixture to valid LLVM constraints is a small test-only change and preserves the intended register/indirect-output distinction. Omitting the mixed case loses the coverage needed to catch wrong argument indexing. Relaxing compiler verification or attributing the failure to stock BPF would test a different contract. Today’s generic assembly lifting still must preserve real Linux operands and pass the unchanged stock verifier; this host input repair changes neither runtime semantics nor performance. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [committed fixture](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a/tools/componentizer/idioms/fixture.ll).

## Decision and rule location

The fixture was corrected and the raw failure retained. The existing LLVM verification step in the [historical runner](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a/tools/componentizer/idioms/test_census.py) catches this observed input bug; it is not a new product admission gate. [AGENTS.md](../../AGENTS.md) keeps host diagnostics distinct from execution evidence. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [committed fixture](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a/tools/componentizer/idioms/fixture.ll).

## Notice it early

Verify hand-written LLVM input before interpreting a pass failure. Include mixed direct-register and indirect-memory outputs with the actual argument mapping, and retain failed setup diagnostics alongside the corrected test. [Assembly write detection](assembly-write-destination-census.md) records the separate census omission. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [committed fixture](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a/tools/componentizer/idioms/fixture.ll).
