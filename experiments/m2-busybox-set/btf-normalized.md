# Minimal BusyBox kernel execution set

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Trace kernel revision: `860ca4a0b403a18ce27a7244d7084b8bd0f6fff5`; image SHA-256: `59455fe22039bdf30ca3c08a5039526f4e5a9a4ebe3c7d24d7b8015ad45c2ca8`. Real KVM guest: four vCPUs, function tracer enabled after `/init` mounted tracefs, tracing stopped after `busybox sh -c 'echo EBPFOS | cat; cat /hello'` returned. Per-CPU entries: `[8774, 4520, 73168, 25542]`; overruns and dropped events: zero.

**1,038 distinct ftrace-visible kernel function addresses executed** in 112,004 entries. By exact symbol name against the matching-image vmlinux LTO census: 1,038 joined, 76 compiled to BPF, 10 accepted by the matching image's stock verifier; 0 unmatched and 0 ambiguous.

76 BPF objects used LLVM assembly output plus `llvm-mc` ELF emission after direct LLVM object emission failed. Every emitted object was submitted to the stock guest loader.

LLVM 18 emitted 42 redundant BTF line records across 40 objects. The generic
normalizer removed only later records at an already represented instruction;
36 objects had no duplicate. It retained the first source location, all BTF
types and function records, and byte-identical executable sections. The
original 6 admissions remain; 4 more (`sigaction_compat_abi`,
`__x64_sys_rseq`, `arch_cpu_idle_exit`, `inode_just_drop`) now pass. This is
metadata repair, not bytecode rewriting or a verifier change. The optional
IR line-location coalescing diagnostic left 29/30 original line-info cases
blocked; raw diagnostic: `results/m2-btf-trial-20261002/`.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/m2-btf-trial-20261002/`, `results/m2-busybox-btf-normalized-20261002/trace`, `results/m2-busybox-btf-normalized-20261002`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#btf-normalized).
