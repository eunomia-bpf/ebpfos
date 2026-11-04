# Wait registration operands and cleanup paths — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**86 registration-candidate calls and 85 cleanup calls in 84 original IR functions.** 76 registration sites have a same-function cleanup with identical cast-stripped head and entry operands; 51 have an individual matching cleanup that CFG-postdominates the registration site. Neither observation proves an inverse effect, complete retirement or a safe restart.

The read-only C++ LLVM18 pass `ebpfos-wait-effects` records thirteen declared wait/swait APIs on the saved canonical linked IR. The API prototypes take the head at argument0 and entry at argument1. Casts and aliases of called functions are resolved structurally; compiler suffixes stay in output. Registration APIs are candidates: `prepare_to_wait_event` can remove the entry and return an interruption error, rather than register it. The report never treats every call as one new runtime effect.

Pairs are intraprocedural, from the same wait or swait family. Both pointer operands must be exactly the same LLVM Value after pointer-cast stripping. Equal base hints, distinct GEPs, loads or repeated runtime values are not substituted as identity. Base hints record LLVM underlying-object observations only; alloca bases are neither escaped-lifetime nor live-object proofs. Identical SSA operands reused across loop iterations can designate different runtime registrations; the report has no temporal operation identities.

CFG postdominance uses LLVM PostDominatorTree plus instruction order for same-block pairs. Registration dominance is reported separately. These are normal CFG facts, not eventual cleanup, termination, atomicity or cancellation invariant proofs. Multiple alternative cleanups may jointly cover exits without any single one postdominating a registration. An interrupted/suspended prefix can still hold a live entry before its recorded cleanup.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/m2-wait-effects-20261007`, [m2-wait-effects-20261007.tar.gz record](../../archive/history/data/m2-wait-effects-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#wait-effects).
