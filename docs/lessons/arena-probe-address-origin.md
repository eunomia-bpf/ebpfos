# An arena probe cast a map immediate instead of its mapped address

A pointer-coherence experiment can test the wrong address if it converts the map-immediate register rather than the intended userspace arena address. A resulting failed read then cannot establish that user and kernel mappings disagree.

## What happened

On 2026-09-19 [4ec6c54c](https://github.com/eunomia-bpf/ebpfos/commit/4ec6c54c) corrected two arena echo programs that applied `BPF_ADDR_SPACE_CAST` immediately after `BPF_PSEUDO_MAP_FD`. They instead loaded the explicit arena base before conversion. After separate oracle repairs, KVM observed both sent 64-bit words correctly. The commit withdrew the earlier incoherence interpretation.

The invalid run remains `results/arena-echo-20260919/`; intermediate and corrected results are `results/arena-echo-corrected-kvm-20260919/` and `results/arena-echo-corrected-kvm-20260919-v2/`. These are historical arena-storage-kernel controls, not current stock typed-memory evidence; this lane did not repeat them.

## Root cause

The probe used the map-immediate value as if it were the mapped userspace virtual address. The failure therefore did not exercise the stated address relation.

## Options and trade-offs

Blaming arena coherence avoids harness inspection but leaves the failed observation unexplained. Constructing the intended address explicitly is small diagnostic work and preserves the question. It establishes only coherence for the tested words; it does not grant type, field or lifetime authority or validate an arena compatibility architecture. P3/P4 still require actual pointer contracts and faithful Linux behavior, and no performance claim follows.

## Decision and rule location

The diagnostic source owns its actual test address; [AGENTS.md](../../AGENTS.md) owns withdrawn erroneous interpretations and truthful verifier identity. [Design Verification](../design.md) still requires typed static safety.

## Notice it early

Trace register origins through map load, address load and conversion, and compare the resulting address with the actual mapping before interpreting memory observations.

## Related lessons

[arena confinement](arena-confinement.md), [pointer roundtrip origin](pointer-roundtrip-origin.md), [workload oracle boundaries](workload-oracle-boundaries.md).
