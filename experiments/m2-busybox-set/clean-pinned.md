# Minimal BusyBox kernel execution set

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Trace kernel revision: `f1b88ef8f`; image SHA-256: `3e12ce2d205fc500c6360dfd82a7d289556c158e06f80088d08684784457d1ad`. Clang/LLVM 18.1.3 built the clean archived source from that pinned gitlink; config SHA-256: `b4443ef57542ef491f73e8f4f262887388f24f180977e8b07990074f6fb8c485`. Real KVM guest: four vCPUs, function tracer enabled after `/init` mounted tracefs, tracing stopped after `busybox sh -c 'echo EBPFOS | cat; cat /hello'` returned. Per-CPU entries: `[16807, 16832, 72120, 5339]`; overruns and dropped events: zero.

**1,039 distinct ftrace-visible kernel function addresses executed** in 111,098 entries. By exact symbol name against the matching-image vmlinux LTO census: 1,039 joined, 76 compiled to BPF, 10 accepted by the matching image's stock verifier; 0 unmatched and 0 ambiguous.

76 BPF objects used LLVM assembly output plus `llvm-mc` ELF emission after direct LLVM object emission failed. Every emitted object was submitted to the stock guest loader.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/m2-busybox-clean-census-20261002/trace`, `results/m2-busybox-clean-census-20261002/census`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#clean-pinned).
