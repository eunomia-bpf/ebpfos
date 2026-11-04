# Minimal BusyBox kernel execution set

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Trace kernel revision: `08c459978`; image SHA-256: `d8757ca022232c9e5fa2f0525fcf2be35291531dc27bb9d1273d77ba448bb67c`. Clang/LLVM 18.1.3 built the clean archived source from that pinned gitlink; config SHA-256: `b4443ef57542ef491f73e8f4f262887388f24f180977e8b07990074f6fb8c485`. The linked IR has 20,777 defined functions. Real KVM guest: four vCPUs, function tracer enabled after `/init` mounted tracefs, tracing stopped after `busybox sh -c 'echo EBPFOS | cat; cat /hello'` returned. Per-CPU entries: `[16574, 24362, 7396, 57117]`; overruns and dropped events: zero.

**976 distinct ftrace-visible kernel function addresses executed** in 105,449 entries. By exact symbol name against the matching-image vmlinux LTO census: 976 joined, 72 compiled to BPF, 10 accepted by the matching image's stock verifier; 0 unmatched and 0 ambiguous.

The runner selected 977 names: 976 traced names plus the formerly admitted control `task_work_match`, which this trace did not happen to execute. Of those, 73 compiled to BPF and 11 passed the stock verifier. All ten previously admitted controls still passed. `__file_ref_put` is the new admission: its old image failed BTF line validation with `Invalid insn code at line_info`. All 73 emitted objects used LLVM assembly output plus `llvm-mc` ELF emission after direct LLVM object emission failed, and each was submitted to the stock guest loader.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/m2-busybox-clean-line-census-20261002/trace`, `results/m2-busybox-clean-line-census-20261002/census`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#clean-line-pinned).
