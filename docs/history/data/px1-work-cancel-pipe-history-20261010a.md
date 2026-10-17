# Work cancellation joins executions without undoing pipe history

Recorded from `results/px1-work-cancel-pipe-history-20261010a/`. A GCC/G++ 13.3.0 native module and C++ client run on four-vCPU KVM, Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 with QEMU 8.2.2. Each case uses a fresh Linux pipe and ordered workqueue. Native completion gates arrange pending first work, running before/after its pipe write, or a fully joined first write followed by a pending retry of the same request.

The [outcome extract](px1-work-cancel-pipe-history-20261010a.outcomes.csv) preserves actual cancellation results, parked checkpoints, retained progress and complete received bytes through EOF, with matched controls. Cancellation can return true after removing a pending retry even though the earlier invocation already completed its full output. Retrying solely on that Boolean duplicates the pipe output; retaining the earlier result avoids the repeat in the matched control. Running cancellation joins the entered callback and does not undo a write already completed while status was still in progress. Every final status/result can look correct despite different histories.

The existing extractor preserves the original console and removes only the observed watchdog insertion from a parsing view, recording its exact fragment/index in the CSV. Initial physical-line extraction failure stays separate from the one successful guest execution. The owner [analysis](../../../experiments/proto/archive/performance/work-cancel-pipe-history/analysis.md), [cancellation lesson](../../lessons/px1-work-cancel-pipe-history.md) and [serial lesson](../../lessons/interleaved-serial-records.md) retain these boundaries. Timings include the configured gate hold, scheduling and diagnostic work, not a general cancellation or replacement bound.

Current assessment: cancellation's Boolean describes pending work rather than all past request effects. The deliberately chosen retry policies are fixture controls, not Linux automatic behavior. This tests resident identical layouts and full writes without partial I/O, racing enqueues, rollback, layout migration, expired pointers or code retirement. No eBPF compilation, stock admission or general replacement protocol follows.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
