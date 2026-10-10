# Historical WK retention/report recheck

Raw: `results/m2-wk-retention-recheck-20261009.tar.gz`.
[CSV extract](m2-wk-retention-recheck-20261009.tar.gz.001.csv) preserves the
saved join measurements, graph/core scope, identities, limitations and report
observations. This is a report of completed WK `20261009T091650Z`, not the
current `110731` headline. This review ran no compiler or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| M2 reads retained WK outcomes and recomputes report counts | 0 compiler gains; prior-batch comparison explicitly skipped | Saved WK/M2 closure-count agreement; no new execution or source-equivalence test. |

The historical original-function cohort has 20,965 measured bodies: 13,572
compiled, 2,676 own-body admitted and 2,492 closure-complete. Its saved
auxiliaries report 355 measured, 223 compiled, 11 admitted and ten
closure-complete. The frozen configured-image view reports 21,462 names,
20,994 measured, 2,684 admitted and 2,500 closure-complete. The historical
core archive contains 2,081 image members; this recheck reports 2,079
measured, 738 compiled, 52 admitted and 45 closure-complete. Those old graph
measurements are preserved without re-ranking or replacing today's CORE.

The saved previous run is `wk-20261009T061904Z`. WK-reported deltas are −13
compiled, +76 admitted and +77 closure-complete. M2 skipped its independent
prior-batch comparison, so those deltas do not establish named gains/losses
or per-rule attribution here. The report records per-subprogram measurement,
external shared state, log level 2 and ordinary BPF sections; no collection
recovery or attribution correction is recorded.

Saved failures include unresolved symbols and ELF sections, unresolved
indirect targets, and the other classes retained in the CSV. A successful
named-body check does not imply an executed entry or admitted callee closure.
Compiler identity is Ubuntu LLVM 18.1.3; canonical stock image/BTF digests
are `b068d04e3e74` / `2148e80a7b61`. Full identities and paths remain in the
extract. These are the saved measurement inputs, not a fresh identity check
or an all-eBPF BusyBox boot.

Prior reader-v9 inspection streamed selected text in full. Repeated identical
log lines retain counts and source coordinates rather than repetition order;
artifact classifications remain build diagnostics. Earlier bounded-reader
history remains in Git. Canonical IR/BTF/images and objects were not copied;
CSV observations are unchanged.
## Retention

Raw removed after this analysis and its CSV were pushed (commit `3f47bd8b`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
