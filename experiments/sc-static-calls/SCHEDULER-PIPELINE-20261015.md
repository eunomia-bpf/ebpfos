# Scheduler checked dispatch in the standard pipeline — 2026-10-15

| Rule / group | Size | Advanced / admitted / lost | Differential test |
|---|---:|---|---|
| Import typed checked entries after ordinary closed dispatch | 159 affected scheduler functions | **159 source functions advance**: 152 calls + 66 addresses; admission unmeasured; LLVM-validity losses **0** | Whole affected group passes the standard pass; four automatic no-op controls preserve bitcode exactly |
| Ignore killed debug locations during prototype recovery | 15 locations in 5 functions | Combined scope previously crashes; now completes | 322 host controls, including 136 empty-location mutations; conflicting/erased signatures still refuse |

The normal `ebpfos-indirect-lower` pipeline now tries matching native BTF and
definitions automatically after closed-set lowering. No new flag or WK recipe
is needed. An absent/unrelated native set skips checked lowering without
creating metadata. Definitions without matching image exports still refuse.
Two unknown wide signatures remain unchanged. No pointer permission, prototype
matching rule, verifier rule, budget, KOperation or native export is changed.

Only the 159 affected source bodies were transformed; no module/full-image
compilation or admission batch ran. A read-only module inspection found no
additional nested constant-expression/aggregate address uses, so no such rule
was added. The matched compiler test uses an unregistered generated object,
not a running kernel. **P image registration, safe failure handling, published
eBPF entry lifetimes, real-entry execution and WK admission/closure remain
pending.** No new execution/differential result is claimed; the preceding
640 host comparisons remain a separate result.

[Counts](SCHEDULER-PIPELINE-20261015-counts.csv),
[complete affected group](SCHEDULER-PIPELINE-20261015-functions.csv).
WK's completed baseline remains 518 compiled / 139 own-body / 92 closed,
including 97 indirect-call first stops; its next full/scoped run owns any
acceptance delta. Raw: `results/sc-registered-dispatch-20261015/evidence.tar.gz`
(frozen source, crash trace, commands, mutation controls, generated native BTF,
standard-pipeline and missing-export reports). Canonical IR/BTF borrowed in
place; LLVM 18.1.3. Build outputs retire after push.
