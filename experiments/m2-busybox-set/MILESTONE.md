# First complete BusyBox subsystem: candidates

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

> Subsystem selection and P10 work are deferred until the common core is admitted; see [STATUS.md](STATUS.md).

Matching minimal configuration: `20261006-2d3e88d9f` ([inputs](canonical.json)); original LLVM18.1.3 linked IR. Headline: **101/21,462 confirmed closure-complete** (checked entry contexts). No complete candidate subsystem has a completed end-state closure admission test.

P10 requires two complete compiled pipe variants running concurrently in two kernel views: one process creates pipes through the specialized variant while another uses the compiled Linux variant. Change the first process's view at its task quiescent point while the other retains its view. Both variants, their entire callee closures and the compiled entry/object-binding, migration, rollback and independent handover runtime must be stock-admitted in their real contexts. Native Linux runs separately as the differential oracle; it is not the other runtime view.

| Binding or difference | Required evidence |
| --- | --- |
| Task entries | Per-task syscall/fault entry bindings; fork inheritance and explicit exec selection; quiescent view change without retagging existing objects |
| Object operations | A pipe keeps its creating implementation behind file/inode/buffer operations, including inherited or passed descriptors used by another view; complete live-object, frame and code-reference discovery |
| Registered callbacks | Wait/timer/work/IRQ effects retain the registering version, including taskless dispatch; rebind and retirement only after their complete domain drains |
| Same-source specialization (level 1) | Source-semantic refinement under recorded assumptions; retire/recompile affected variants when assumptions change |
| Private algorithm/layout (level 2) | Ownership/reachability proof for each affected object domain; all layout users move together, migration preserves abstract state and inverse/abort retains progress |
| Shared global state (level 3) | One implementation for all views by default; different concurrent implementations require the same layout/lock protocol and a proof preserving the common invariants under arbitrary interleaving |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [Saved FIFO analysis and CSV](../../archive/history/data/m2-fifo-record-round-20261007.tar.gz.md), [results/m2-closure-census-20261006.tar.gz](../../results/m2-closure-census-20261006.tar.gz), [results/m2-switching-design-20261006.tar.gz](../../results/m2-switching-design-20261006.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#milestone).

<a id="per-process-part-of-the-first-milestone"></a>
<a id="smallest-entry-envelopes"></a>

[Referenced historical sections](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#milestone).
