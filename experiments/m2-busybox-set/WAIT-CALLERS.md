# Caller state above possible scheduling paths — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**95 selected source callers: 66 have 275 calls with a known direct path to one of the sixteen scheduling APIs.** 10 directly name an API; 265 call a helper. Helper-call boundaries retain 2228 caller-local SSA occurrences, including 1683 pointers. These are possible source paths, not measured waits, restart certifications or complete subsystem closures.

The read-only C++ LLVM18 pass `ebpfos-wait-caller-liveness` computes reverse direct-call reachability from the original sixteen scheduling API names, including aliases/casts and compiler suffixes. A breadth-first witness ends at the first API encountered; recursive cycles with a path to an API are retained with a finite witness. Cycles without a known path add no invented scheduling call. It does not traverse callback tables, indirect calls, assembly transfers or missing bodies.

Caller selection is the published pipe entries and ramfs/tmpfs/tty file-operation entries, plus the twenty switching-related source roots and four wait helpers. The larger construction/lifecycle entry sets are not fully scanned here. Each selected caller is scanned at every direct call whose callee has a known API path. Scheduling in error, allocation, logging or otherwise infeasible source paths is included; this syntactic overapproximation establishes neither actual suspension nor sleep permission.

The existing edge-aware backwards SSA fixed point records values used after each call; the future call result and current arguments stay separate. Dominating allocas are observations, not live memory or escape proofs. Opaque pointers and partial debug labels supply no object identity, bounds or relocation authority. Unknown targets can hide more waits; absence from this inventory cannot certify a caller nonblocking or safe to retire. No code/lowering, restart ABI, migration, admission or compiled drain/runtime is generated.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/m2-wait-callers-20261007`, [results/m2-wait-callers-20261007.tar.gz](../../results/m2-wait-callers-20261007.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#wait-callers).
