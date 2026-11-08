# Argument-sized clearing: failed bitmap-shift closure pilot

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The generic C++ prototype replaces nonvolatile, nonconstant-length LLVM
memset intrinsics with LLVM's standard byte-loop expansion. It removes the
write-contract pass's constant-extent refusal for the three original leaf bodies
`__bitmap_shift_left`, `__bitmap_shift_right` and `__bitmap_complement`.
The composed component still fails stock admission. This is a verified
compile prototype with failure evidence, **not a completed idiom proof or a
rollout**. The retained first failure is `LLVM ERROR: memory intrinsic needs
a constant extent contract` in `before-memory-loops/write-contract.log`,
before codegen; that attempt does not establish a backend failure.

| Attempted closure | Before clearing expansion | After |
| --- | ---: | ---: |
| Source bodies emitted as BPF | 0 | 3 |
| Source bodies admitted in the composed fixture | 0 (no object to load) | 0 |
| Source bodies running as BPF | 0 | 0 |
| Paired native/BPF cases | 0 | 0 |

Completed U contributions remain **46 compiled/admitted/running** (42 scoped
write bodies plus four numeric reference-counter bodies). M2's last committed
headline after `79ce14ae` is **67/21,462** closure-complete (+4 from earlier
range/descriptor evidence, joined while this pilot ran). This failed pilot adds
zero. The latest successful U test remains
[two original bitmap range closures](BITMAP-RANGE-CLOSURES.md): two compiled,
two admitted, two running, 1,024 paired four-vCPU cases with zero differences.
General shared field authority, locking/context, owned allocation, reference
handoff, complete subsystems, switching and kernel boot remain unproven.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-bitmap-shift-closures-20261007`, [results/u-bitmap-shift-closures-20261007.tar.gz (record)](../../history/data/u-bitmap-shift-closures-20261007.tar.gz.md).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#bitmap-shift-closures).
